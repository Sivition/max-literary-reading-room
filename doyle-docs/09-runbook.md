# 09 · Runbook: типовые операции

Все команды — из `new-chat-2/` (если не указан `cd preview`). Не печатайте и не коммитьте токены/ключ.

## А. Проверить, что всё живо после правок

```powershell
# 1. локальный сайт
cd preview\docs; python -m http.server 8765 --bind 127.0.0.1   # отдельное окно
cd ..\..
python work\test_reader.py
python work\check_ids.py
node --check preview\docs\doyle\app.js

# 2. офлайн-очередь
cd preview; $env:DRY_RUN='1'; python editorial\doyle.py; cd ..

# 3. закоммитить и запушить (worktree preview)
cd preview
git add <пути>
git commit -m "..."
git push origin HEAD:main
```

После пуша: Actions → `Reading queues` и Pages должны стать зелёными;
подождать ~1–2 мин и запустить `python work\test_live.py`.

## Б. Добавить новую FB2-книгу в каталог

1. Положить архив в `Doyle/Doyle.<id>.fb2.zip` (оригиналы не удалять).
2. Распарсить: добавить обработку в `work/extract_all.py` (или запустить его для нового id),
   получить `work/editions/<id>.json`.
3. При необходимости добавить алиасы/раздел в `work/rules.py`.
4. Пересобрать каталог и сайт:
   ```powershell
   python work\build_catalog.py
   python work\build_site.py
   ```
5. Пересобрать vault (добавит только новый блоб): `python work\build_vault.py`.
6. Проверить `git status` в `preview/`: новые `docs/doyle/data/...`, `vault/e/<id>.bin`,
   `vault/index.json`; закоммитить и запушить.
7. Права на текст остаются закрытыми до одобрения (см. В).

## В. Одобрить публикацию изданий

Через GitHub: Actions → **Doyle vault approval** → Run workflow
(или `python work\dispatch_approve.py "<токены>" ["<revoke>"]` — скрипт сам шлёт
`confirm=publish` и печатает новый run id):

- approve: `838053` или `work:2` или `838000-838010` (можно через запятую);
- confirm: `publish`; запуск.
- Дождаться зелёного прогона (`python work\wait_run.py <id>`) и Pages; проверить книгу
  на сайте (`python work\test_approved_live.py` / `test_batch2_live.py` или вручную).
- Отозвать: тот же workflow с `revoke=...` и `confirm=publish`.

Массовая публикация очереди уже выполнена (01.01.2027): 62 издания / 33 работы,
коммиты `1444b07`, `3ce0ca2`, `ea2e579`. Перед новой массовой партией:

1. `python work\pending_plan.py` — закрытые работы очереди с размерами изданий;
2. `python work\classify_pending.py > work\classify_pending.out` — проверить омнибусы
   и билингву; при необходимости выбрать конкретные ID вместо `work:<id>`;
3. оценить размер: `python work\estimate_approve.py "<токены>"`;
4. после успешного прогона и `git pull` в `preview/` — синхронизировать мастер:
   `python work\sync_master_catalog.py`, затем `python work\build_site.py` и убедиться,
   что `git status` в `preview/` чистый (каталог воспроизводится байт-в-байт).

**Если approval-прогон умирает `startup_failure` с 0 jobs:** открыть страницу прогона —
там будет аннотация. `…not properly UTF-8 encoded` означает, что секрет `DOYLE_VAULT_KEY`
записан сырыми байтами; нужно перезаписать его base64-строкой через
`python work\set_vault_secret.py` (он шифрует именно `key_b64.encode('ascii')`).
Падение шага валидации после строки `Approved N edition(s)` — это уже после расшифровки;
коммит при этом не создаётся, можно чинить workflow и делать новый dispatch.

Локально:

```powershell
$env:DOYLE_VAULT_KEY=(Get-Content work\vault.key).Trim()
cd preview
python editorial\doyle_approve.py --list
python editorial\doyle_approve.py --approve work:2
python editorial\doyle_approve.py --revoke 838053
```

Мастер `work/catalog.json` синхронизирован с боевым каталогом 01.01.2027
(`work/sync_master_catalog.py`), поэтому повторный `build_site.py` сохраняет approved-статусы.
При ручных правках боевого `docs/doyle/data/catalog.json` сначала перенесите их в мастер
(или снова запустите sync) — иначе пересборка может вернуть старые статусы; см.
[02](02-data-pipeline.md#важно-про-повторную-сборку-после-одобрений).

## Г. Обновить текст/календарь постов

- Тексты: `preview/editorial/doyle-calendar.json` (ровно 362 уникальных, <4096 символов).
- Если добавилось новое название в посте — добавить соответствие в `editorial/doyle-map.json`
  (ключ — точная строка в кавычках из поста, значение — `workId`).
- Проверить: `cd preview; $env:DRY_RUN='1'; python editorial\doyle.py`.
- Закоммитить; `reading-queues` проверит сам.
- Ручная отправка поста **вне расписания** (если GitHub пропустил/сильно задержал cron):
  `mode=publish`, `platform=max|tg|all`, `ids=<индекс поста 0..361>` —
  `python work\dispatch.py publish tg 0`. Индекс — позиция в `doyle-calendar.json`
  (`i = 2*day + slot`, день 0 = 01.01.2027). Защита: `publish_index()` проверяет диапазон;
  MAX пропускает точный дубль текста среди последних 20 сообщений; для TG дедупа нет —
  запускайте только если соответствующего schedule-прогона ещё не было (проверить
  `python work\sched_runs.py`), иначе будет два одинаковых поста.

## Д. Обновить закрепы

- Только проверка (ничего не меняет):
  ```powershell
  python work\dispatch.py check all
  python work\wait_run.py <runId>
  ```
- MAX (право pin есть): `python work\dispatch.py setup max`.
- TG (права «Изменение сообщений» и «Удаление сообщений» у бота есть с 01.01.2027 15:30 МСК):
  `python work\dispatch.py setup tg` — правит существующий пин на месте (id 4) и проверяет
  `PIN_TEXT` с t.me-кнопками; если прав когда-то не окажется, preflight заблокирует запуск
  и подскажет, что включить владельцу в канале → Администраторы → бот.
- Удалить конкретные TG-сообщения (например, дубликат id 6 — уже удалён 01.01.2027):
  `python work\dispatch.py cleanup-tg tg 6`.
- Перепрошить кнопки уже опубликованных TG-постов после смены формата ссылок (без изменения
  текста): режим `relink-tg`, в `ids` — пары `<tg message_id>:<индекс поста очереди>`,
  например `python work\dispatch.py relink-tg tg "7:0"` (пост 7 = пост 0 очереди, книга 10).
  Несколько пар через запятую. Индекс нужен, чтобы восстановить правильный `doyle_book_<workId>`.
- **Формат TG-ссылок Дойла (с 01.01.2027 вечером):**
  `https://t.me/ChehovReadingRoomBot/doyle?startapp=doyle_book_<workId>` — это именное
  Mini App `doyle` (BotFather `/newapp`, URL `.../doyle/`). Старый формат
  `t.me/ChehovReadingRoomBot?startapp=...` открывает **чеховский** Main Mini App и для Дойла
  не используется. Если приложение `doyle` когда-нибудь пропадёт — восстановить через
  @BotFather → `/newapp` (или `/editapp`): title «Читальня Дойла», URL
  `https://sivition.github.io/max-literary-reading-room/doyle/`, short name `doyle`,
  фото 640×360 (`work/doyle_app_640x360.jpg`); демо-GIF можно пропустить (`/empty`).
- Если setup создаёт новый пин повторно — проверьте `is_ours()` и формат старого сообщения;
  логи `check` печатают права бота, закреп и последние обновления `getUpdates`.
- Проверить содержимое канала глазами без токенов: копия профиля Firefox владельца
  (`work/ff_tg_profile*`) + `work/tgweb_shot.py`, `work/tgweb_open_channel.py`
  (Selenium + geckodriver, headless). Не запускайте копию одновременно с активным
  использованием Web K — сессия может уйти в «Переподключение…».

## Проверка плановой публикации

- Список schedule-прогонов: `python work\sched_runs.py` (Дойл) или `python work\all_sched.py`
  (все workflow с cron).
- Логи конкретного прогона: `python work\wait_run.py <runId>` или `python work\run_logs.py <runId>` —
  искать `MAX sent <mid> work N`, `Telegram sent <message_id> work N` или `MAX: already sent`.
- Ожидание нового прогона (фоново): `python work\wait_sched_long.py 21:00` (UTC HH:MM) или
  `python work\wait_sched_long.py 2027-01-02T07:00:00Z` (ISO).
- Контроль состояния: `python work\dispatch.py check all` → `MAX last messages` (последний пост
  с payload `doyle_book_<id>`) и `TG pinned` (пин с t.me-кнопками). Текст TG-поста через Bot API
  не читается (истории канала у бота нет) — ориентир на строку `Telegram sent` в логе.
- 01.01.2027: cron `0 7 * * *` → run `53158605949` (15:26 UTC, задержка 8 ч 26 мин):
  `Telegram sent 7 work 10`, `MAX sent mid.ffffb476c8369aa301a2d1dc8d341d88 work 10`.

## Е. Отладка публикации

- MAX: `MAX_*` ошибки вида `MAX POST /messages: HTTP 4xx` — проверить токен, права бота,
  размер текста (<4096), формат `attachments`; дедуп по последним 20 сообщениям.
- TG: ошибка печатает тело ответа (`Telegram sendMessage HTTP 400: ...`).
  Частые причины: `chat not found` (бот не в канале), `not enough rights` (права),
  `message is too long`, `BUTTON_URL_INVALID`.
- Кнопки MAX не видны/не работают: проверить `button_payloads` в логе отправки и что payload
  начинается с `doyle`; маршрут в `docs/index.html` должен распознавать `doyle_book_<id>`.
- Книга не открывается: проверить, что `textPath` существует в репозитории и задеплоен
  (Pages), что JSON валиден и содержит непустой `blocks`; для vault-издания — что оно approved.
- Прогресс не восстанавливается: ключ `pos:<editionId>` в localStorage с префиксом
  `doyle-reader-v1:`; позиция сохраняется с дебаунсом 350 мс и на `pagehide`.

## Ж. Перевыпустить документацию / состояние

- Документы проекта лежат в `preview/doyle-docs/` и `preview/DOYLE_READER.md`; правки —
  обычным коммитом в `main` (Pages markdown не отдаёт как сайт, но файлы видны на GitHub).
- Локальный файл для нового чата: `STATE_DOYLE.md` в корне рабочей папки (в git не входит).
  После существенных изменений обновляйте и его, и `doyle-docs/STATUS.md`.

## З. Роллбек

- Сайт: `git revert <commit>` в `preview` и push; Pages переопубликуется.
- Одобренная книга: workflow `revoke` (или удалить `docs/doyle/data/editions/<id>.json`,
  вернуть статус в `catalog.json` вручную и закоммитить).
- Закреп MAX: отредактировать/открепить вручную в клиенте либо повторный `setup`
  (он идемпотентен и стремится править существующий пин).
- Vault: зашифрованные блобы можно оставить; безопасность зависит от ключа. При компрометации
  ключа — пересобрать vault с новым ключом (см. [06](06-workflows-secrets.md#ротация-doyle_vault_key)).
