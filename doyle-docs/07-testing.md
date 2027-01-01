# 07 · Тестирование и проверки

## Автоматические проверки в CI

- **Reading queues offline checks** (`reading-queues.yml`):
  - `py_compile editorial/doyle.py editorial/doyle_approve.py`;
  - `python editorial/daily.py`, `python editorial/wells_daily.py` (существующие самопроверки);
  - `DRY_RUN=1 python editorial/doyle.py` — все 362 поста, маппинг, URL, кнопки, пин;
  - инлайн-Python: `len(q)==len(set(q))==362`, длины < 4096; 26 воскресных постов Чехова;
    `doyle-map.json` (61 название → существующие id); vault index (617) и соответствие размеров `.bin`.
- **Reader checks** (`reader-checks.yml`): чеховский `docs/app.js`, уникальность ID, каталог, SW.
- **Reader platform checks**: общий runtime.
- **Doyle vault approval** содержит собственную валидацию каталога после одобрения.

Последние прогоны на момент документации: `reading-queues` — **success** на `d8483aa`, `e3dff93`,
`d39903b`, `bf1fad7`, `1b7b6b5`; `reader-checks` — success; Pages — success. Первый
`Doyle Telegram and MAX` (`52982289718`, push d8483aa) — **failure** по причине прав/верификации
пинов; после исправлений ручные прогоны `check`/`setup` — success (MAX setup `52988698409`).
01.01.2027: `check all` (`53116034474`) подтвердил `has_main_web_app=true`, `can_edit_messages=false`;
`work/test_startapp.py` и `work/test_live_startapp.py` — все PASS на `bf1fad7`.
После выдачи прав (владелец, ~15:30 МСК): `check tg` `53138637184` — `can_edit_messages=true`,
`can_delete_messages=true`; `setup tg` `53138729585` — `Telegram: edited existing pin 4`,
`Telegram pinned message verified: 4`; `cleanup-tg tg 6` `53138966729` — `TG deleted message 6`;
контрольный `check tg` `53138822405` — пин 4 = `PIN_TEXT` с t.me-кнопками
(`?startapp=doyle`, `?startapp=doyle_book_1`). Затем:
`publish tg` без индекса `53140718713` — ожидаемый отказ валидации (`publish: set workflow
input ids…`, failure); `work/test_schedule.py` — 30 проверок PASS (включая `publish_index`);
schedule `0 7 * * *` `53158605949` (01.01.2027 15:26 UTC, head `68dccde`, success) —
`MAX sent mid.…d1dc8d341d88 work 10`, `Telegram sent 7 work 10`; контрольный `check all`
`53158806020` (success) — в MAX последний пост «📖 «Голубой карбункул»…» с payload
`doyle_book_10`, TG-пин `message_id=4` с t.me-кнопками. `work/test_live.py` и
`work/test_live_startapp.py` — все PASS на `68dccde` (Pages `53140616943`).
Вечером 01.01.2027 добавлены прогоны approval: `53160668195` — startup_failure (бинарный
секрет), `53160891010` — падение валидации пути (данные уже расшифрованы, но коммит не создан),
`53174199200` — успех партии 1 (12 изданий, `1444b07`), `53175717227` — успех партии 2
(50 изданий, `ea2e579`); Pages для обоих коммитов — success, `reader-checks` и
`multiplatform reader checks` на `3ce0ca2` — success. После публикации `test_live.py`,
`test_approved_live.py`, `test_batch2_live.py` и обновлённый `test_reader.py` (97 книг,
pending-пример — работа 13) — все PASS.

## Локальные тесты (Playwright + Chromium)

Установка (один раз):

```powershell
python -m pip install playwright beautifulsoup4 lxml pynacl cryptography
python -m playwright install chromium
```

Локальный сервер:

```powershell
cd preview\docs
python -m http.server 8765 --bind 127.0.0.1
```

### `work/test_reader.py` — основной функциональный прогон

Отдельный контекст 1280×900 и мобильный 390×844. Проверяет:

- загрузку каталога (**97 из 97** доступных работ после одобрения FB2 01.01.2027; до этого — 64), 20 кнопок разделов;
- поиск («баскервиль» → 1 карточка; мягкая морфология);
- раздел «Шерлок Холмс» (66 карточек);
- карточку «Собака Баскервилей»: 14 изданий, кнопки чтения, отсутствие «Скачать», 4 рекомендации;
- чтение `w19`: 1547 блоков, URL `?book=29&edition=w19`, титульный разворот
  (`#book-text .tp-title`, автор, надзаголовок), TOC (30 глав), переход по главе;
- прогресс/время, изменение шрифта (18→20 px) и интерлиньяжа, цикл тем `light→paper→dark→light`;
- дочитывание до 100%, панель finish, отметку «прочитано»;
- перезагрузку: восстановление позиции (скролл > 500), темы `paper`, размера шрифта;
- карточку «Продолжить», статистику `Прочитано: 1 из 97`;
- избранное, историю, раздел прочитанных;
- полный каталог (`allbooks`): закрытая работа 13 «Палец инженера» без кнопки «Читать»,
  2 pending-издания, deep link `?book=13` открывает карточку (работа 2 «Знак четырёх»
  с вечера 01.01.2027 открыта и больше не может быть pending-примером);
- легаси `#b19` → `?book=29&edition=w19`;
- случайную книгу; `?book=4` → автозапуск `w00`;
- корневой маршрут `index.html?startapp=doyle_book_4` и `?startapp=doyle`;
- мобильный вид: нет горизонтального скролла в каталоге и ридере, панель видна.

Запуск:

```powershell
$env:PYTHONIOENCODING='utf-8'
python work\test_reader.py            # итог: ERRORS: []
```

### `work/test_startapp.py` и `work/test_live_startapp.py` — открытие из Telegram/MAX

Проверяют launch-параметры Mini App (локально и на боевом Pages):

- `index.html?tgWebAppStartParam=doyle_book_4` → `/doyle/?book=4&edition=w00`, открыт текст;
- `index.html#tgWebAppData=...start_param%3Ddoyle_book_4&tgWebAppStartParam=...` (как в Telegram) → то же;
- `index.html#tgWebAppData=...start_param%3Ddoyle_book_4&tgWebAppVersion=7.0` → то же;
- `index.html?startapp=doyle` → `/doyle/` (каталог, без книги);
- `index.html?WebAppStartParam=doyle_book_9` (MAX) → `/doyle/?book=9`;
- прямой `/doyle/?tgWebAppStartParam=doyle_book_4#tgWebAppData=...` и `/doyle/?startapp=doyle_book_4`
  (fallback внутри `doyle/app.js`);
- отсутствие JS-ошибок (`pageerror`) в каждом сценарии.

### `work/test_tg_banner.py` — полоса «Открыть в мини-приложении» для старых ссылок

Запуск локально: `python work/test_tg_banner.py`; по бою: `BASE=https://sivition.github.io/max-literary-reading-room python work/test_tg_banner.py`.
Проверяет: на каноническом `/doyle/` полосы нет; старый пин-URL `doyle/index.html?v=1#b2`
открывает книгу и показывает полосу с `?startapp=doyle_book_10`; × скрывает её и после
перезагрузки она не возвращается; Telegram-браузер (UA `Telegram-Android`) показывает полосу
в каталоге (`startapp=doyle`) и в книге (`startapp=doyle_book_4`), href обновляется при
возврате в каталог; в Mini App (`#tgWebAppData=...`) полосы нет даже на `index.html`-пути;
при `Referer: https://web.telegram.org/a/` полоса показывается в обычном браузере. Все PASS
локально и на Pages (`c46eb35`).

### `work/test_schedule.py` — окно доставки cron-постов

Импортирует `editorial/doyle.py` (без сети) и проверяет `scheduled_index`: слот 0 — с 10:00 МСК
тех же суток, слот 1 — с 19:00 МСК, вечерний запуск после московской полуночи доставляет
вчерашний слот 1 (в т.ч. 30 июня → 1 июля 00:30), до начала/после конца календаря — `None`,
утренний запуск после полуночи пропускается; все 362 индекса достижимы, разрешаются в работы
каталога, кнопка первого поста — `https://t.me/chehovreadingroombot?startapp=doyle_book_10`.
Все PASS.

### `work/test_approved_reader.py` — vault-издания в ридере

Временно одобряет `work:2` и `435219`, проверяет:

- обычное FB2 `838053`: 2702 блока, TOC 91, переход по главе;
- детали: 3 читаемых издания работы 2;
- двуязычное табличное `435219` (работа 9): 593 `.trow`, 1186 `.tc`, > 93 тыс. символов;
- мобильный ридер без overflow;
- затем отзывает всё через `--revoke` и проверяет возврат каталога.

### `work/test_approve.py` — vault-скрипт

Approve `838053`, `work:2`, идемпотентность, `--list`, revoke, побайтовая идентичность
`catalog.json` после цикла, отказ при неверном ключе.

### `work/test_live.py` — боевой сайт

Те же ключевые сценарии против `https://sivition.github.io/max-literary-reading-room/doyle/`:
каталог **97**, OG-мета, поиск, чтение, TOC, тема, deep link, `wikisource.html` (73 записи),
корневой `?startapp=doyle_book_4`, мобильный overflow. Последний прогон (вечер 01.01.2027,
после `ea2e579`) — **все PASS**.

### `work/test_approved_live.py` и `work/test_batch2_live.py` — проверка одобренных FB2 на бою

Появился после массовой публикации FB2 01.01.2027. Проверяют:

- все опубликованные JSON-файлы изданий доступны на Pages и содержат непустые `blocks`
  (12 в первой партии, 50 во второй);
- каждая работа открывается и рендерится (`.blk`/`.trow`), переключатель изданий показывает
  все читаемые издания, каждое издание открывается по `?book=…&edition=…`;
- дефолтные издания после реордера (`547480`, `295677`, `493328`, `475323`, `295792`, `185533`);
- TOC и переход по главе на крупной книге (82, прыжок ~49 000 px);
- отсутствие горизонтального overflow на мобильном для тяжёлых книг (82, 72, 69, 104 и первой партии);
- отдельно: полнота текста `28223` (рассказ в 3 длинных абзацах, финал на месте) и
  root-маршрут `?startapp=doyle_book_82` → `?book=82&edition=185533`.
Оба прогона — **PASS** (у `test_batch2_live.py` один порог был смягчён для длинно-абзацного
издания `28223`: критерий — длина отрендеренного текста > 12 000 символов).

### E2E в Telegram Web K (реальный клик по кнопке канала)

Когда сеть Telegram доступна, копия профиля Firefox владельца + Selenium позволяют
проверить весь путь без телефона:

- `work/verify_named_app.py [startParam]` — клик по ссылке именного приложения в BotFather,
  «ЗАПУСТИТЬ», проверка iframe с `sivition.github.io` и контента ридера;
- `work/e2e_channel_button.py doyle_book_10 e2e_post7` — открывает канал
  `#-5772785233`, находит `a.reply-markup-button` с нужным href, кликает, проходит диалог
  запуска и проверяет `tgWebAppStartParam` в iframe и открытую книгу (`#book-text`);
- `work/bf_step.py send|click|dump` и `work/bf_paste_photo.py` — шаги BotFather
  (создание именного Mini App; загрузка фото через буфер обмена).
Последний прогон 01.01.2027 ~20:35 UTC: кнопка поста 7 → «Голубой карбункул» внутри
Telegram, скриншот `work/e2e_post7_1.png`.

### Прочие проверки

```powershell
node --check preview\docs\doyle\app.js
python work\check_ids.py          # все $('id') из app.js существуют в index.html, нет дублей
node --test preview\docs\wells\shared\reader-ui.test.cjs   # общий ReaderUI не сломан
python work\check_approval_wf.py # компиляция python-блока из doyle-approve.yml
```

`release/prepare.py::guard_chekhov` запускается в release-процессе; локально его полный прогон
требует базовый коммит `ad183f2…` (можно докачать `git fetch origin <sha>`) и аргументы draft.
Проверка **наших** изменений отдельно: `work/check_guard.py` (список наших файлов против правил
guard и сравнение `SiteTags` root `index.html` с `HEAD` — идентичны).

## Ручная проверка в реальных клиентах (ещё не выполнена автоматически)

- Открыть MAX-канал → закреп → обе кнопки (`Открыть читальню`, `Читать «Этюд…»`);
  посты начнутся с 01.01.2027 (до этого cron безопасно выходит по дате).
- Открыть TG-канал: кнопки новых постов (`t.me/ChehovReadingRoomBot?startapp=doyle_book_<id>`)
  должны открывать Mini App внутри Telegram. На 01.01.2027 права боту выданы, пин `id 4`
  отредактирован на t.me-кнопки, дубликат `id 6` удалён прогоном `cleanup-tg`; в Telegram Web K
  кнопка пина открывает диалог запуска веб-приложения «Читальня Чехова». Первый плановый пост
  опубликован schedule-прогоном `53158605949` в 15:26 UTC 01.01.2027: TG `message_id=7`
  (кнопка `?startapp=doyle_book_10`), MAX `mid.…d1dc8d341d88` (`doyle_book_10`). Осталось
  проверить реальный запуск читалки внутри клиента (iOS/Android/Desktop) и вечерний слот
  01.01.2027 (пост 1, cron `0 16 * * *`).
- Проверить чтение на реальных iOS/Android (особенно `position:sticky` панели и восстановление скролла).

## Скриншоты-артефакты (локально в `work/`, не в git)

- `shot_catalog.png`, `shot_reader.png`, `shot_mobile_catalog.png`, `shot_mobile_reader.png`;
- `shot_approved_desktop.png`, `shot_approved_mobile.png`, `shot_tables_desktop.png`;
- `ref_chekhov_*.png`, `ref_christie_*.png`, `ref_wells_mobile.png`, `ref_doyle_mobile.png` —
  сравнение с эталонными читалками;
- `probe_open_0..2.png` — проверка старой TG-ссылки и start-param.
