# STATUS · Текущее состояние и следующие шаги

Обновлено: 01.01.2027, ~19:00 МСК. HEAD `main`: **`68dccde`** (код; поверх — коммиты документации).
Это копия операционного состояния; расширенная версия для передачи в новый чат —
`STATE_DOYLE.md` в корне рабочей папки (вне git).

## Готово и проверено

- Новая читальня Дойла задеплоена: <https://sivition.github.io/max-literary-reading-room/doyle/>.
- Каталог 411 работ / 690 изданий; 73 издания Викитеки (64 работы) читаются; 617 FB2 — в vault.
- **01.01.2027 — выравнивание UX (шаг 1):** книжный титульный разворот как у Чехова
  (надзаголовок, крупный серифный заголовок, автор, переводчик, разделитель), компактная
  липкая панель в один ряд с тонкой полосой прогресса, крупные кнопки «Читать» / «Отметить
  прочитанным».
- **01.01.2027 — подсказка для старых ссылок:** при открытии старой ссылки
  (`doyle/index.html?v=1#bN`), из браузера Telegram или по редиректу с `web.telegram.org`
  над контентом показывается полоса «Открыть в мини-приложении» с t.me-ссылкой на текущую
  книгу (`?startapp=doyle_book_<id>`) или каталог (`?startapp=doyle`). Внутри Mini App полоса
  не появляется; × скрывает её на сессию. Версии: `styles.css?v=4`, `app.js?v=5`;
  `work/test_tg_banner.py` — все PASS локально и на бою.
- **01.01.2027 — Telegram открывает Mini App, а не GitHub:** кнопки TG-постов и пина теперь
  ведут на `https://t.me/ChehovReadingRoomBot?startapp=doyle_book_<id>` / `?startapp=doyle`
  (как у Чехова/Уэллса/Кристи). Корневой `docs/index.html` разбирает `tgWebAppStartParam`,
  `tgWebAppData.start_param`, `WebAppStartParam`/`startapp` и уводит в `/doyle/?book=<id>`;
  `doyle/app.js` дополнительно понимает start-параметры сам и сохраняет launch-hash.
  Проверено: `has_main_web_app=true`, `work/test_startapp.py` и `work/test_live_startapp.py`
  — все PASS на бою.
- **01.01.2027, ~15:30 МСК — Telegram-пин исправлен и дубликат удалён:**
  - владелец выдал боту в канале права «Изменение чужих публикаций» и «Удаление чужих
    публикаций»; `check tg` (`53138637184`): `can_edit_messages=true`,
    `can_delete_messages=true`, `has_main_web_app=true`;
  - `setup tg` (`53138729585`): `Telegram: edited existing pin 4`,
    `Telegram pinned message verified: 4`;
  - `cleanup-tg tg 6` (`53138966729`): `TG deleted message 6` (дубликат-кандидат);
  - контрольный `check tg` (`53138822405`): пин `message_id=4` = `PIN_TEXT`, кнопки
    `https://t.me/chehovreadingroombot?startapp=doyle` и `https://t.me/chehovreadingroombot?startapp=doyle_book_1`;
  - в Telegram Web K (копия профиля Firefox) в канале кнопки пина —
    `a.reply-markup-button` с этими t.me-ссылками; клик по «Открыть читальню» открывает
    диалог запуска веб-приложения «Читальня Чехова» («При запуске веб-приложения Вы
    подключитесь к его сайту» → ОТМЕНА / ЗАПУСТИТЬ), т.е. startapp распознан клиентом.
    Полный запуск внутри клиента и на iOS/Android — проверить вручную.
- **Расписание:** окно публикации приведено к логике `telegram_daily.py` (слот 0 — при
  `now.hour >= 10`, слот 1 — при `now.hour >= 19` МСК), плюс вечерний cron, переваливший за
  московскую полночь, доставляет вчерашний слот 1 (`scheduled_index`, `work/test_schedule.py`):
  задержанный GitHub-cron не теряет пост.
  - **01.01.2027, 15:26 UTC (18:26 МСК): первый плановый пост опубликован.** Cron `0 7 * * *`
    задержался на 8 ч 26 мин и создал schedule-run **`53158605949`** (head `68dccde`,
    success): `MAX sent mid.ffffb476c8369aa301a2d1dc8d341d88 work 10`,
    `Telegram sent 7 work 10` — пост 0 «📖 «Голубой карбункул» / Что можно узнать о незнакомце
    по его старой шляпе?» с кнопкой `https://t.me/chehovreadingroombot?startapp=doyle_book_10`
    (TG) и `open_app` `doyle_book_10` (MAX). Контрольный `check all` `53158806020`: в MAX
    последнее сообщение — новый пост с payload `doyle_book_10`; TG-пин `message_id=4`
    с t.me-кнопками на месте. Текст TG-поста бот прочитать не может (нет истории), но он
    отправлен тем же проверенным `tg_markup()`.
  - **Ручная отправка на случай пропуска cron** (добавлена 01.01.2027, коммит `68dccde`):
    режим `publish` (`python work\dispatch.py publish all|tg|max <индекс 0..361>`, индекс
    проверяется `publish_index()`). Для TG дедупа нет — запускать, только если
    соответствующего schedule-прогона ещё не было (`python work\sched_runs.py`); для слота 0
    безопасно после 00:00 МСК, т.к. утренний cron, опоздавший после полуночи, уже ничего
    не отправит. Подробности — в [09-runbook.md](09-runbook.md#г-обновить-тексткалендарь-постов).
  - **Вечерний слот 01.01.2027** (cron `0 16 * * *`, пост 1 «🔎 «Голубой карбункул» ·
    Вечерняя подсказка»): на 19:00 МСК ещё не запускался; вчера `0 16` стартовал в 21:38 UTC
    (00:38 МСК). Если он перевалит за московскую полночь, `scheduled_index` доставит
    вчерашний слот 1 (пост 1) — перенос через полночь проверяется в проде.
- Функциональные тесты `work/test_reader.py` (v3/v4), vault-тесты `test_approve.py` /
  `test_approved_reader.py`, боевой `test_live.py` — **все PASS**; CI (reading-queues,
  reader-checks, Pages) зелёные.
- Vault (AES-256-GCM+gzip, 617 блобов ≈115 МБ) и секрет `DOYLE_VAULT_KEY` работают;
  approval workflow с подтверждением `publish` готов к массовой публикации.
- Очередь 362 постов (01.01–30.06.2027, 10:00/19:00 МСК) полностью сопоставлена с каталогом
  (`editorial/doyle-map.json`, 61 работа); dry-run проходит; cron в `.github/workflows/doyle.yml`.
- Корневой маршрут `doyle` / `doyle_book_<id>` в `docs/index.html` работает для MAX и Telegram.
- **MAX-закреп обновлён и верифицирован:** сообщение
  `mid.ffffb476c8369aa301a2ccab758d10a2`, кнопки `doyle` и `doyle_book_1`
  (прогоны `52988698409`, `52989970621`). MAX-бот не имеет `post_edit_delete_message`:
  старые сообщения не редактируются/не удаляются, но пин заменён через `PUT`.
- Документация собрана в `doyle-docs/` (этот каталог) + `DOYLE_READER.md`.

## Telegram: что сделано и что осталось

Права бота в канале `-1005772785233`: `status=administrator`, `can_post_messages=true`,
`can_edit_messages=true`, `can_delete_messages=true`, `can_pin_messages=null` (в каналах
закрепление доступно с правом редактирования), `can_promote_members=false`.
`has_main_web_app=true`.

- Пин `message_id=4` отредактирован на месте: текст `PIN_TEXT`, кнопки
  `t.me/Chehovreadingroombot?startapp=doyle` и `?startapp=doyle_book_1`.
- Дубликат-кандидат `message_id=6` (сообщение с тем же текстом и кнопками, отправленное
  неудачным прогоном 31.12) удалён.
- В канале: пин 4 (новый текст), вступительный пост владельца (31.12, 12:01,
  «Утром на Бейкер-стрит нашли шляпу и гуся…»), служебное сообщение о закреплении и
  **первый плановый пост `message_id=7`** (01.01.2027 15:26 UTC, «Голубой карбункул»,
  кнопка `t.me/chehovreadingroombot?startapp=doyle_book_10`; `Telegram sent 7 work 10`).
- Проверить в реальном клиенте (iOS/Android/Desktop): клик по кнопке пина/поста открывает
  читальню как Mini App внутри Telegram. В Telegram Web K подтверждён только диалог запуска
  веб-приложения (локально `web.telegram.org` и `api.telegram.org` сейчас недоступны —
  таймаут сети, поэтому визуальную проверку в Web K повторить не удалось).

## Что ещё осталось

- Проверить вечерний слот 01.01.2027 (пост 1, cron `0 16 * * *`) и дальнейшую ежедневную
  работу cron; при пропуске — `publish` вручную (см. «Расписание»).
- Проверить реальное открытие Mini App в iOS/Android-клиентах MAX и Telegram (кнопка пина и
  кнопка поста `message_id=7`).
- UX-шаг 2 (полный вариант A из [04-reader-frontend.md](04-reader-frontend.md#план-выравнивания-с-чеховым-и-кристи)):
  подключить общий `shared/reader-ui.js` / `reader-boot.js` / `reader-ui.css` и перестроить
  `index.html`/`app.js` по шаблону Кристи; обновить селекторы `work/test_reader.py` и
  сравнительные скриншоты `work/ref_*.png`.
- Одобрить первую партию FB2 (кандидаты: `work:2` Знак четырёх, `work:51` Долина страха,
  `work:31` Пляшущие человечки, `work:3` Пять зёрнышек и др.) — только после явного
  подтверждения пользователя, через `doyle-approve` workflow с `confirm=publish`.
- При правках `app.js/styles.css` повышать `?v=N` в `docs/doyle/index.html`.
- ~~Сделать резервную копию `work/vault.key` вне рабочей папки~~ — сделано 01.01.2027:
  `C:\Users\Siv\Documents\Codex\doyle-vault-backup\vault.key` (SHA-256 совпадает) + `README.txt`.
- Не трогать `room/`, `wells/`, читальни Чехова/Уэллса/Кристи и их секреты.

## Ключевые идентификаторы

- Репозиторий: <https://github.com/Sivition/max-literary-reading-room>
- Сайт: <https://sivition.github.io/max-literary-reading-room/doyle/>
- MAX-канал: `-83052718548317`; TG-канал: `-1005772785233`
- MAX-бот: `se1000000160_bot` (user_id 636667040); TG-бот: `@ChehovReadingRoomBot` (id 9045585910)
- TG-пин: `message_id=4` (новый текст + t.me-кнопки); дубликат `6` удалён
- TG-пост 0 (01.01.2027): `message_id=7`, кнопка `t.me/chehovreadingroombot?startapp=doyle_book_10`
- MAX-пин: `mid.ffffb476c8369aa301a2ccab758d10a2`
- MAX-пост 0 (01.01.2027): `mid.ffffb476c8369aa301a2d1dc8d341d88`, payload `doyle_book_10`
- Важные прогоны Actions: `52982289718` (первый setup, failure → разбор),
  `52985656703`/`52986610955`/`52989970621`/`52991634802` (check), `52988698409` (MAX setup success),
  `53116034474` (check all 01.01.2027), `53138637184` (check tg: права выданы),
  `53138729585` (setup tg: пин 4 отредактирован), `53138966729` (cleanup-tg: удалён 6),
  `53138822405` (check tg: пин 4 = PIN_TEXT + t.me-кнопки),
  `53158605949` (schedule `0 7 * * *` 01.01.2027 15:26 UTC: пост 0 → TG 7, MAX `…d1dc8d341d88`),
  `53158806020` (check all: MAX-пост 0 с `doyle_book_10`, пин 4 на месте),
  `53140718713` (dispatch publish tg без индекса — ожидаемый отказ валидации, failure)
