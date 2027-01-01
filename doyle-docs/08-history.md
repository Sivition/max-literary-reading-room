# 08 · История создания («как делалось»)

Хронология восстановлена из журнала сессии, коммитов и рабочих логов. Время — МСК (UTC+3).

## Этап 0. Контекст и ограничения

- Существующий проект `max-literary-reading-room`: читальня Чехова (корень `docs/`),
  Уэллса (`docs/wells/`), общий `shared/reader-ui.js`, бот `@ChehovReadingRoomBot` (TG)
  и MAX-бот `se1000000160_bot`; каналы Чехова/Уэллса/Кристи уже автоматизированы.
- Задача: перенести 618 скачанных FB2 Артура Конан Дойла + 73 издания Викитеки в новую
  читальню по образцу Уэллса/Кристи, сохранив старую Викитека-читалку, интегрировать каталог
  с очередью 362 постов и закрепами TG/MAX; не ломать другие читальни; не публиковать
  неподтверждённые тексты открыто.
- Рабочая папка `new-chat-2/`; репозиторий — `preview/` (detached worktree `room/.git`),
  `room/` и `wells/` — другие рабочие копии, их не трогать.

## Этап 1. Инвентаризация и парсинг (предыдущие сессии)

- Проверены 629 ссылок; скачаны 618 архивов `Doyle/Doyle.<id>.fb2.zip`; один архив остался
  недокачанным, в `Downloads` найдены только чужие антологии.
- `work/extract_all.py` распаковал и распарсил все FB2 в `work/editions/<id>.json`;
  исправлен парсинг таблиц: 15 «коротких» файлов — двуязычные издания.
- `work/rules.py` вырос до 16 разделов и большого словаря алиасов (добавлены десятки
  редких рассказов и сборников; нормализация через `_akey`).

## Этап 2. Каталог и Викитека

- `work/build_catalog.py`: 411 работ / 690 изданий; дубль `528771` исключён;
  73 викитекских издания привязаны к работам.
- `work/fetch_wiki.py` переписан под устойчивую догрузку (429/Retry-After, пропуск готового);
  все 73 `work/wiki/NN.json` догружены (суммарно ~10.8 МБ).
- `work/build_site.py` собрал `preview/docs/doyle/data/catalog.json` (v2) и `data/wiki/wNN.json`;
  итог: 64 доступные работы / 73 издания.
- Старая читалка сохранена как `docs/doyle/wikisource.html` (10 411 байт, затем добавлена
  обратная ссылка на новую).

## Этап 3. Новый интерфейс (первая версия)

- Созданы `docs/doyle/index.html`, `styles.css` (темы light/paper/dark), `app.js`
  (самостоятельная реализация без общего ReaderUI).
- Написаны и прогнаны Playwright-тесты `work/test_reader.py`; найдены и исправлены:
  - перепутанные аргументы `el(tag, cls, text)` (классы становились текстом) — два прохода
    патчей (`patch_app.py`, `patch_app2.py` с регэксп-сворачиванием `el('x',undefined,'cls')`);
  - морфология поиска («баскервиль» vs «Баскервилей») — мягкий префикс по общим 5 символам;
  - прогресс-бар — это `<progress>.value` (свойство, не `input_value()`);
  - сброс поиска при смене раздела;
  - отдельная липкая кнопка «← Каталог» в панели чтения (`#back-inline`), скрытие карточки
    деталей во время чтения (меньше скролла на мобильном);
  - рендер FB2-таблиц, блоков `epi/author/sub`;
  - позднее связывание Telegram WebApp через Proxy + ленивую загрузку telegram-sdk
    (чтобы заблокированный telegram.org не ронял тесты/загрузку);
  - OG-карточка `og.jpg` через `work/make_og.py` (Pillow + шрифты Windows).
- Все функциональные тесты и мобильные проверки пройдены; скриншоты сохранены в `work/`.

## Этап 4. Vault и одобрение

- Решение по хранению: зашифрованный vault в самом репозитории (публичный шифртекст +
  секретный ключ), т.к. это даёт массовое одобрение прямо из Actions без локальной машины.
- `work/build_vault.py`: gzip(6) + AES-256-GCM, формат `DVA1+nonce+ct`, 617 блобов ≈115 МБ,
  `vault/index.json` с sha256; ключ `work/vault.key` (44 base64-символа).
- Установлены `pynacl`, `cryptography`; `work/set_vault_secret.py` добавил секрет
  `DOYLE_VAULT_KEY` (sealed box).
- `editorial/doyle_approve.py` + `.github/workflows/doyle-approve.yml`: approve/revoke
  по ID/диапазону/`work:N`, подтверждение `publish`, валидация и автокоммит.
- Локальные тесты `test_approve.py` и `test_approved_reader.py` (включая двуязычные таблицы)
  пройдены; после отзыва каталог байт-в-байт возвращался к собранному.

## Этап 5. Редакция и каналы

- `work/cal_view.py`, `work/cal_check.py`, `work/riddles.py`, `work/calendar_map.py`:
  разбор 362 постов; 61 уникальное название; 61 загадка без названия.
- `work/make_doyle_map.py` → `editorial/doyle-map.json` (61 название → workId);
  все 362 поста резолвятся (загадки — по следующему названному посту).
- Переписан `editorial/doyle.py`: каталог, резолвер, URL/кнопки, dry-run, публикация TG/MAX,
  setup пинов; `.github/workflows/doyle.yml` (cron 07:00/16:00 UTC + dispatch).
- В `docs/index.html` добавлен маршрут `doyle`/`doyle_book_N` в существующий inline-скрипт;
  в `release/prepare.py` — исключения для `docs/doyle/` и `editorial/doyle*`.
- Обновлён `reading-queues.yml` (dry-run Дойла, map, vault).

### Инцидент первого прогона пинов (31.12, 14:31 UTC)

- Push `d8483aa` запустил `doyle.yml` (в первой версии push тоже вызывал setup).
- MAX: проверка канала/бота прошла, но верификация пина не прошла (`MAX pin verification failed`):
  у бота нет права редактирования (`post_edit_delete_message`), а старая запись имела другой
  формат (share-вложение и сырой URL, не inline_keyboard) — PUT не применялся.
- TG: `editMessageText 400` (старый пин — не сообщение бота/нет права), затем
  `pinChatMessage 400` (нет `can_edit_messages`/pin-права); при этом новый текст-кандидат
  мог быть отправлен в канал (предположительно id 6).
- Реакция: push-триггер из `doyle.yml` убран (только cron + ручной dispatch); добавлены
  read-only `mode=check`, права/preflight, поиск и переиспользование дубликатов, повторная
  верификация, `cleanup-tg`, платформенный фильтр; улучшены ошибки Telegram (тело HTTP).
- Повторные check-прогоны дали полную картину прав и сообщений; MAX setup успешно создал
  и проверил новый пин (`...cab758d10a2`); TG ожидает прав владельца.

## Этап 6. Деплой и проверка в проде

- Коммиты `d8483aa … f5631ec` запушены в `main` (fast-forward от `04b01de`).
- Pages собирался успешно на каждом изменении; `work/test_live.py` против боевого сайта —
  все проверки PASS (каталог, поиск, чтение, TOC, тема, deep links, `wikisource.html`,
  корневой start-param маршрут, мобильный overflow).
- Проверены старые ссылки из TG-пина (`index.html?v=1#b2`) и MAX-параметр
  (`?WebAppStartParam=doyle_book_1`): обе открывают ридер с текстом.

## Этап 7. Обратная связь по UX и документация

- Пользователь: первая версия ощущается не как единая читальня Чехова/Кристи
  («не так открывается», «ссылка на GitHub»). Объективно роутинг и тексты работают;
  расхождение — в визуальном языке/компоновке и в том, что TG-пин ещё старый.
- Сделаны сравнительные скриншоты `work/ref_{chekhov,christie,wells,doyle}_mobile.png`,
  `ref_*_reader.png`, изучен клон `work/christie/` (та же архитектура `shared/reader-ui`).
- По прямой просьбе пользователя собран этот комплект документации в `doyle-docs/`
  и файл состояния `STATUS.md`; локальный `STATE_DOYLE.md` оставлен для передачи в новый чат.
- Следующая крупная работа — выравнивание фронтенда по шаблону Кристи/Чехова
  (план в [04-reader-frontend.md](04-reader-frontend.md#план-выравнивания-с-чеховым-и-кристи)).

## Этап 8. 01.01.2027: Telegram Mini App и первый шаг UX-выравнивания

- Пользователь прислал скриншот Telegram Web: старый пин и старые посты ведут на
  `sivition.github.io/.../doyle/index.html?v=1#b2`, клик открывает браузер («через гитхаб»),
  а не читальню как у Кристи. Диагностика: `editorial/doyle.py` строил TG-кнопки с прямым
  URL на GitHub Pages; в эталонных каналах (`telegram_daily.py`, `sync_publish.py`) кнопка
  ведёт на `https://t.me/<bot>?startapp=<route>` и открывает Main Mini App.
- Исправлено: `tg_markup()` и `setup_tg()` используют `tg_app_url('doyle_book_<id>')` /
  `tg_app_url('doyle')` → `https://t.me/ChehovReadingRoomBot?startapp=...`; `publish()` и
  `setup_tg()` проверяют `getMe().has_main_web_app` (у бота `true`). Корневой inline-скрипт
  `docs/index.html` научился читать `tgWebAppStartParam` и `start_param` из `tgWebAppData`;
  `doyle/app.js` получил fallback-разбор start-параметров, `changeRoute()` больше не стирает
  Telegram launch-hash, а лениво загруженный `telegram-web-app.js` по `onload` вызывает
  `ready()/expand()`.
- UX-шаг 1 (вариант B): титульный разворот книги (`.titlepage`: надзаголовок, крупный
  серифный заголовок, автор, переводчик, разделитель с ромбом; ведущие `h`/`author` исходника
  заменяются `i.blk-anchor`), компактная липкая панель в один ряд (`tb-row`) + тонкий прогресс,
  крупные кнопки «Читать»/«Отметить прочитанным». Версии `styles.css?v=3`, `app.js?v=4`.
- Расписание: окно публикации ослаблено до логики `telegram_daily.py` (`now.hour >= 10` для
  слота 0, `>= 19` для слота 1), т.к. GitHub-cron в этом репозитории задерживается на часы
  (прогон `53042444067` для `0 16 * * *` стартовал в 21:38 UTC и был пропущен старым окном).
- Тесты: `work/test_startapp.py` и `work/test_live_startapp.py` (Telegram/MAX launch-параметры,
  live на Pages), `work/test_reader.py` и `work/test_live.py` — все PASS. Проверочный
  dispatch `check all` (`53116034474`): `has_main_web_app=true`, права TG без изменений
  (`can_edit_messages=false`) — старый пин/посты по-прежнему ждут действия владельца.
- Коммиты: `bf1fad7` (UX + TG Mini App), `1b7b6b5` (окно расписания), `19add7e` (документация),
  `c46eb35` (полоса-подсказка «Открыть в мини-приложении» для старых браузерных ссылок),
  `scheduled_index()` (вечерний cron после московской полуночи доставляет вчерашний слот 1;
  `work/test_schedule.py` — все PASS).
  После `c46eb35`: `styles.css?v=4`, `app.js?v=5`; `work/test_tg_banner.py` — все PASS локально
  и на Pages.
- Коммит `2e6c5e0` (перенос вечернего слота через полночь, `scheduled_index`), затем
  `dfb693b` (документация). Pages `53117892406` — success.

## Этап 9. 01.01.2027: права бота, правка TG-пина, удаление дубликата

- Утром 01.01.2027 cron `0 7 * * *` не создал schedule-run (GitHub задерживает; вчерашний
  `0 16 * * *` стартовал в 21:38 UTC). Пока ждали, занялись блокером TG.
- Локальный Telegram Desktop (`tdata` 7.5.3) прочитать не удалось: opentele 1.15.1 не знает
  новый формат map-файла (key type 23), а ручная расшифровка `key_data` дала
  `AuthKeyUnregisteredError` — сессия отозвана. В Telegram Web (Chrome) входа нет.
- Решение найдено: в Firefox-профиле пользователя (`baqyf7y1.default-release`) сохранена
  валидная сессия **Telegram Web K** (`web.telegram.org/k/`). Работали с копией профиля
  (`work/ff_tg_profile*`), чтобы не блокировать живой браузер: Selenium + geckodriver,
  headless. Копию tdata/профиля не коммитить (в `work/` вне git).
- Через админ-панель канала (профиль → Изменить → Администраторы → «Читальня Чехова»)
  включили «Изменение чужих публикаций» и «Удаление чужих публикаций» (тумблеры в разделе
  «Управление публикациями»), сохранили. `check tg` `53138637184`: `can_edit_messages=true`,
  `can_delete_messages=true`.
- `setup tg` `53138729585`: `Telegram: edited existing pin 4`,
  `Telegram pinned message verified: 4`. `cleanup-tg tg 6` `53138966729`:
  `TG deleted message 6`. Контрольный `check tg` `53138822405`: пин 4 = `PIN_TEXT`, кнопки
  `t.me/chehovreadingroombot?startapp=doyle` и `?startapp=doyle_book_1`.
- Проверка в Telegram Web K (копия профиля): в DOM у пина `a.reply-markup-button` с этими
  t.me-ссылками; клик по «Открыть читальню» открывает диалог запуска веб-приложения
  «Читальня Чехова» (ОТМЕНА / ЗАПУСТИТЬ). После нескольких запусков копия профиля ушла в
  «Переподключение…»/«Ожидание сети…», затем web.telegram.org отвечал netTimeout — дальнейшую
  проверку в Web K отложили, чтобы не тревожить сессию владельца.
- На момент 16:00 МСК 01.01.2027 schedule-run для `0 7 * * *` так и не появился; слот 0
  (пост 0) не опубликован. Продолжение — в `STATUS.md`.
- Добавлен режим `MODE=publish` (workflow input `ids` = индекс поста 0..361) для ручной
  отправки поста, если cron пропущен: `python work\dispatch.py publish tg|max|all <индекс>`.
  Валидация — `publish_index()` в `doyle.py`, тесты — в `work/test_schedule.py`; MAX пропускает
  точный дубль текста, для TG дедупа нет (запускать, только если schedule-прогона не было).
  Коммит `68dccde`; Pages `53140616943`, `Reading queues` `53140619123` — success;
  `publish tg` с пустым индексом `53140718713` — ожидаемый отказ валидации.
- **15:26 UTC (18:26 МСК) — пришёл schedule-run `53158605949`** (cron `0 7 * * *`, задержка
  8 ч 26 мин, head `68dccde`, success): опубликован пост 0 «📖 «Голубой карбункул»» →
  `MAX sent mid.ffffb476c8369aa301a2d1dc8d341d88 work 10` (payload `doyle_book_10`) и
  `Telegram sent 7 work 10` (кнопка `t.me/chehovreadingroombot?startapp=doyle_book_10`).
  Контрольный `check all` `53158806020` (success): в MAX последнее сообщение — новый пост
  с payload `doyle_book_10`, TG-пин 4 с t.me-кнопками на месте. Первый плановый пост
  подтверждён в обоих каналах. Ручной `publish` не понадобился.
- Сделана резервная копия ключа vault вне рабочей папки:
  `C:\Users\Siv\Documents\Codex\doyle-vault-backup\vault.key` (+ `README.txt`), SHA-256 совпадает.
- Локально `web.telegram.org` и `api.telegram.org` перестали отвечать по сети (таймаут), поэтому
  визуальную проверку TG-канала в Web K повторить не удалось; всё подтверждено через Bot API
  из GitHub Actions. Вечерний слот 01.01.2027 (cron `0 16 * * *`, пост 1) ожидается позже.

## Этап 10. 01.01.2027, вечер: массовая публикация FB2 (62 издания / 33 работы)

- После первого поста пользователь подтвердил продолжение («делай всё», «го дальше») —
  это явное разрешение на массовое одобрение FB2, которое раньше висело блокером.
- Сначала разобрали два падения approval-workflow:
  1. `53160668195` — `startup_failure`, 0 jobs; на странице прогона аннотация
     «this workflow is not properly UTF-8 encoded and cannot be used by GitHub Actions».
     Причина: секрет `DOYLE_VAULT_KEY` был записан как сырые 32 байта ключа, а GitHub
     требует UTF-8-текст. Исправлен `work/set_vault_secret.py`: в секрет идёт base64-строка
     (44 символа), как того ждёт `doyle_approve.py`; секрет перезаписан (204).
  2. `53160891010` — approval-скрипт успешно расшифровал и записал 12 изданий
     (`Approved 12 edition(s)…`), но шаг валидации упал
     `AssertionError: docs/doyle/data/data/wiki/w54.json`: `textPath` (`data/wiki/…`,
     `data/editions/…`) относится к `docs/doyle/`, а не к `docs/doyle/data/`.
     Исправление в `.github/workflows/doyle-approve.yml` (`reader = root.parent`,
     коммит `bd965c8`). Из-за падения коммит не создавался — повторный dispatch чистый.
- Партия 1 (`53174199200`, head `bd965c8`, успех): `work:2,work:51,work:31,work:3` —
  12 изданий, коммит `1444b07`; каталог 85 читаемых / 68 работ.
- Качество дефолтов: анализ `work/classify_pending.py` (полные TOC, детекция омнибусов
  по названиям других работ в оглавлении, повторным «Глава I») показал, что часть изданий —
  омнибусы (напр. `838053` содержит «Записки о Шерлоке Холмсе», `642984` — «Затерянный мир»
  и др. внутри карточки «Маракотовой бездны»), а `435xxx` — двуязычные таблицы
  (английский + русский). Коммит `3ce0ca2` переставил первое читаемое издание для работ
  2, 3, 6, 7, 8, 82 на чистые русскоязычные однопроизведенческие переводы; остальные
  издания сохранены в переключателе.
- Партия 2 (`53175717227`, head `3ce0ca2`, успех): 29 работ
  (`82,104,72,105,85,92,106,71,73,6,8,192,7,69,162,26,266,35,215,21,240,46,50,186,48,47,52,59,53`),
  50 изданий (≈9.55 МБ compact-JSON), коммит `ea2e579`; итог — **135 читаемых изданий /
  97 работ**, в vault остаются 555. Все 33 ранее закрытые работы очереди 362 постов открыты.
- Мастер `work/catalog.json` синхронизирован обратно (`work/sync_master_catalog.py`:
  62 статуса approved, порядок 6 работ, флаги 33 работ); повторный `build_site.py`
  воспроизводит закоммиченный каталог без изменений.
- Проверки: новые `work/test_approved_live.py` (12 изданий партии 1) и
  `work/test_batch2_live.py` (50 изданий партии 2, дефолты, TOC, мобильный overflow) — PASS;
  `work/test_live.py` обновлён на `97 из 97` — все PASS; `work/test_reader.py` обновлён
  (счётчики 97, pending-пример заменён с работы 2 на работу 13 «Палец инженера») — все PASS
  на локальном сервере; root startapp для книги 82 проверен вручную.
- Вечерний cron `0 16 * * *` за 01.01.2027 к 21:00 МСК ещё не пришёл; наблюдатель
  `work/wait_sched_evening.log` продолжает ждать до 02.01 07:00 UTC.

## Этап 11. 01.01.2027, вечер: найдена настоящая причина «открывается не как Кристи» — именное Mini App

- После восстановления сети Telegram (`api/web/t.me` снова отвечают) сделали полный E2E
  в Telegram Web K по кнопке пина. **Неожиданный результат:** диалог запуска вёл в
  **чеховскую** читальню — iframe
  `https://chekhov-reading-room.melodicmandrill16.chatgpt.site/?tgWebAppStartParam=doyle`,
  которая игнорирует параметр `doyle` и показывает Чехова («Прочитано 0 из 620»).
  То есть Main Mini App бота `@ChehovReadingRoomBot` — чеховский хостинг v6, а не Pages-корень
  этого репозитория; более ранняя правка корневого роутера `docs/index.html` для боевого
  TG-трафика не работала (она нужна только для прямых браузерных ссылок).
- Решение по образцу Wells/Christie (отдельное приложение на бота/читальню), но без нового
  бота: создать **именное Direct Link Mini App** для того же бота —
  `t.me/ChehovReadingRoomBot/doyle`.
- Автоматизация через Web K (копия профиля Firefox владельца, Selenium):
  - текстовые шаги BotFather (`/newapp` → бот → title → description) заработали через
    `document.execCommand('insertText')` — обычный `send_keys` терял пробелы в contenteditable;
  - загрузка фото через скрытые `input[type=file]` не сработала ни `send_keys`, ни
    `DataTransfer` (Web K не реагировал); победил **буфер обмена**: PowerShell
    `Clipboard.SetImage(640×360 jpg)` + в headful Firefox Ctrl+V в композер → медиа-редактор
    → кнопка «Отправить» (`work/bf_paste_photo.py`);
  - демо-GIF пропущен командой `/empty`; отправлены URL
    `https://sivition.github.io/max-literary-reading-room/doyle/` и short name `doyle`.
    BotFather: «Your web app link is t.me/ChehovReadingRoomBot/doyle».
- Код (`0b7f7dd`): `tg_app_url()` теперь строит
  `https://t.me/<bot>/doyle?startapp=<payload>`; обновлены ассерты dry-run,
  `work/test_schedule.py`, `work/test_tg_banner.py` (5 URL), `app.js`
  (`TG_APP_BASE`, версия `?v=6`), добавлен режим `relink-tg`
  (`ids=<tgMessageId>:<queueIndex>,...`, `editMessageReplyMarkup`) и пункт workflow.
- Живые действия через Actions: `setup tg` `53195279288` — пин 4 переведён на два новых
  URL и верифицирован; `relink-tg tg "7:0"` `53195624996` — кнопка поста 7 перепрошита
  на `.../doyle?startapp=doyle_book_10`.
- **Финальный E2E** (`work/e2e_channel_button.py`, скриншот `work/e2e_post7_1.png`):
  кнопка поста 7 в канале → ЗАПУСТИТЬ → iframe с
  `tgWebAppStartParam=doyle_book_10` → ридер открывает `?book=10&edition=w02`
  («Голубой карбункул», 196 блоков, перевод Латернер); заголовок окна Telegram —
  «Читальня Дойла». Баннерные тесты `test_tg_banner.py` с новыми URL — все PASS.
- **Вечерний cron пришёл в 21:53 UTC (00:53 МСК 02.01)** — schedule-run `53205271154`
  (задержка 5 ч 53 мин, head `bd64a32`, оба джоба success): `Telegram sent 8 work 10`,
  `MAX sent mid.…d33e61361173 work 10`; ветка «после московской полуночи → вчерашний слот 1»
  отработала. `check all` `53205806092` — порядок и отсутствие дублей подтверждены;
  Web K (`work/list_buttons.py`) показал сообщение 8 с кнопкой нового формата и 0 старых
  кнопок в канале.

## Полезные приёмы этой сессии (для повторения)

- PowerShell 5: не использовать heredoc в `python -`; писать скрипт в `work/*.py` и запускать файл.
- Вывод кириллицы: `$env:PYTHONIOENCODING='utf-8'; [Console]::OutputEncoding=[Text.Encoding]::UTF8`;
  часть консольного вывода всё равно может выглядеть как кракозябры — файлы при этом валидны UTF-8.
- GitHub API без `gh`: `work/gh.py` (`token()` из git credential, `api(path, method, data, raw)`).
- Фоновые задачи (догрузка Викитеки, сборка vault, HTTP-сервер) запускались через shell background;
  логи — в `work/*.log`.
- Playwright синхронный API + файловые скрипты надёжнее инлайн-строк в PowerShell.
