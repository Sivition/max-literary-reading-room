# STATUS · Текущее состояние и следующие шаги

Обновлено: 01.01.2027, ~12:15 МСК. HEAD `main`: **`2e6c5e0`**.
Это копия операционного состояния; расширенная версия для передачи в новый чат —
`STATE_DOYLE.md` в корне рабочей папки (вне git).

## Готово и проверено

- Новая читальня Дойла задеплоена: <https://sivition.github.io/max-literary-reading-room/doyle/>.
- Каталог 411 работ / 690 изданий; 73 издания Викитеки (64 работы) читаются; 617 FB2 — в vault.
- **01.01.2027 — выравнивание UX (шаг 1):** книжный титульный разворот как у Чехова
  (надзаголовок, крупный серифный заголовок, автор, переводчик, разделитель), компактная
  липкая панель в один ряд с тонкой полосой прогресса, крупные кнопки «Читать» / «Отметить
  прочитанным». Версии: `styles.css?v=3`, `app.js?v=4`.
- **01.01.2027 — подсказка для старых ссылок:** пока старый TG-пин нельзя отредактировать,
  при открытии старой ссылки (`doyle/index.html?v=1#bN`), из браузера Telegram или по редиректу
  с `web.telegram.org` над контентом показывается полоса «Открыть в мини-приложении» с t.me-
  ссылкой на текущую книгу (`?startapp=doyle_book_<id>`) или каталог (`?startapp=doyle`).
  Внутри Mini App полоса не появляется; × скрывает её на сессию. Версии: `styles.css?v=4`,
  `app.js?v=5`; `work/test_tg_banner.py` — все PASS локально и на бою.
- **01.01.2027 — Telegram открывает Mini App, а не GitHub:** кнопки TG-постов и пина теперь
  ведут на `https://t.me/ChehovReadingRoomBot?startapp=doyle_book_<id>` / `?startapp=doyle`
  (как у Чехова/Уэллса/Кристи). Корневой `docs/index.html` разбирает `tgWebAppStartParam`,
  `tgWebAppData.start_param`, `WebAppStartParam`/`startapp` и уводит в `/doyle/?book=<id>`;
  `doyle/app.js` дополнительно понимает start-параметры сам и сохраняет launch-hash.
  Проверено: `has_main_web_app=true` (прогон `53116034474`), `work/test_startapp.py` и
  `work/test_live_startapp.py` — все PASS на бою.
- **Расписание:** окно публикации приведено к логике `telegram_daily.py` (слот 0 — при
  `now.hour >= 10`, слот 1 — при `now.hour >= 19` МСК), плюс вечерний cron, переваливший за
  московскую полночь, доставляет вчерашний слот 1 (`scheduled_index`, `work/test_schedule.py`):
  задержанный GitHub-cron не теряет пост.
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
  (прогоны `52988698409`, `52989970621`).
- Документация собрана в `doyle-docs/` (этот каталог) + `DOYLE_READER.md`.

## Блокер Telegram (нужно действие владельца)

Старые TG-сообщения (пин **4**, дубликат-кандидат **6**) и закреплённое сообщение содержат
прямые ссылки `sivition.github.io/.../doyle/index.html?v=1#b2` — при клике открывается браузер
(GitHub Pages), а не Mini App. Исправить их бот не может: у `@ChehovReadingRoomBot` в канале
`-1005772785233` только `can_post_messages=true`; `can_edit_messages=false`,
`can_delete_messages=false`, `can_pin_messages=null`. При этом `has_main_web_app=true`, так что
новые посты уже приходят с правильными кнопками.

1. Telegram → канал «Книги Артура Конан Дойла» → Администраторы → `@ChehovReadingRoomBot`:
   включить **«Редактирование сообщений»** (Edit messages) и **«Удаление сообщений»**
   (Delete messages); если есть отдельный переключатель **«Закрепление сообщений»** — тоже.
2. Сообщить в чат — далее выполняются два прогона Actions → **Doyle Telegram and MAX** →
   Run workflow:
   - `mode=setup`, `platform=tg` — отредактирует старый пин (message_id **4**) на `PIN_TEXT`
     с кнопками `t.me/ChehovReadingRoomBot?startapp=doyle` и `?startapp=doyle_book_1`,
     при необходимости закрепит и верифицирует;
   - `mode=cleanup-tg`, `platform=tg`, `ids=6` — удалит дубликат-кандидат (если id 6 —
     действительно он; проверить по логу `check`).
3. `mode=check`, `platform=tg` — убедиться: `can_edit_messages=true`, пин = `PIN_TEXT` с
   t.me-кнопками.
4. При необходимости вручную в клиенте удалить старые посты с сырыми ссылками (id 4/6 после
   правки/удаления; старый пин станет новым текстом).

До выдачи прав `setup_tg` ничего не отправляет (preflight-блокировка по `can_edit_messages`
и `has_main_web_app`).

## UX: что сделано и что осталось

Пользователь 31.12 вечером: «не так как Агата Кристи или Чехов открывается; не читальня,
а ссылка на GitHub». 01.01.2027 закрыты две основные причины:

- **Открытие из Telegram** — новые посты/пин используют direct-link Mini App
  (`t.me/...?startapp=`), как эталонные каналы; корень и сама читалка понимают
  Telegram-параметры запуска. Старые сообщения — после выдачи прав (см. блокер выше).
- **Экран чтения** — титульный разворот и компактная липкая панель как у Чехова, крупные
  кнопки изданий.

Осталось (полный вариант A из [04-reader-frontend.md](04-reader-frontend.md#план-выравнивания-с-чеховым-и-кристи)):
подключить общий `shared/reader-ui.js` / `reader-boot.js` / `reader-ui.css` и перестроить
`index.html`/`app.js` по шаблону Кристи, чтобы статистика/отметки/прогресс жили в общем
`ReaderUI`; после этого — обновить селекторы `work/test_reader.py` и сравнительные скриншоты
`work/ref_*.png` (эталон в `work/christie/`).

## Что ещё осталось

- После выдачи прав — выполнить `setup tg` + `cleanup-tg ids=6`, проверить в реальном
  Telegram-клиенте клик по кнопке поста/пина (открывается Mini App внутри Telegram).
- После проверки прав владельцем — одобрить первую партию FB2 (кандидаты: `work:2` Знак четырёх,
  `work:51` Долина страха, `work:31` Пляшущие человечки, `work:3` Пять зёрнышек и др. —
  полный список pending из dry-run).
- Проверить реальное открытие в iOS/Android-клиентах MAX и Telegram.
- При правках `app.js/styles.css` повышать `?v=N` в `docs/doyle/index.html`.
- Сделать резервную копию `work/vault.key` вне рабочей папки.
- Не трогать `room/`, `wells/`, читальни Чехова/Уэллса/Кристи и их секреты.

## Ключевые идентификаторы

- Репозиторий: <https://github.com/Sivition/max-literary-reading-room>
- Сайт: <https://sivition.github.io/max-literary-reading-room/doyle/>
- MAX-канал: `-83052718548317`; TG-канал: `-1005772785233`
- MAX-бот: `se1000000160_bot` (user_id 636667040); TG-бот: `@ChehovReadingRoomBot` (id 9045585910)
- Старый TG-пин: message_id 4; сервисное сообщение: 5; вероятный дубликат: 6
- MAX-пин: `mid.ffffb476c8369aa301a2ccab758d10a2`
- Важные прогоны Actions: `52982289718` (первый setup, failure → разбор),
  `52985656703`/`52986610955`/`52989970621`/`52991634802` (check), `52988698409` (MAX setup success),
  `53116034474` (check all 01.01.2027: `has_main_web_app=true`, права TG без изменений)
