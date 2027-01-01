# 01 · Архитектура и карта файлов

## Общая схема

```
Исходные данные (вне git, рабочая папка new-chat-2/)
  Doyle/Doyle.<id>.fb2.zip      618 скачанных FB2-архивов (не удаляются, в git не входят)
  Doyle/reader/                 старая читалка (исторический источник)
  verified.json, catalog-*.log  результаты инвентаризации/проверки ссылок
  work/                         все скрипты сборки, промежуточные данные, тесты, ключи
    meta.json                   метаданные архивов
    editions/<id>.json          распарсенные FB2: blocks/toc/metadata (618 файлов)
    wiki/NN.json                73 текста Викитеки в блоках
    catalog.json                собранный канонический каталог (411 работ / 690 изданий)
    vault.key                   локальный ключ vault (НЕ коммитится)
    *.py                        сборщики, тесты, GitHub/MAX/TG-утилиты

Репозиторий (preview/ = git worktree ветки main Sivition/max-literary-reading-room)
  docs/                         корень GitHub Pages
    index.html                  читальня Чехова + inline-маршрутизатор startapp (в т.ч. doyle)
    doyle/                      НОВАЯ читальня Дойла (этот проект)
      index.html  app.js  styles.css  og.jpg
      wikisource.html           старая читалка (сохранена)
      data/catalog.json         публичный каталог v2 (604 КБ)
      data/wiki/wNN.json        73 текста Викитеки (~10.8 МБ суммарно)
      data/editions/<id>.json   расшифрованные одобренные FB2 (появляются из workflow)
    wells/                      читальня Уэллса (не ломать)
    shared/, app.js, sw.js ...  читальня Чехова (не ломать)
  vault/                        ЗАШИФРОВАННЫЕ FB2 (617 .bin + index.json + README)
  editorial/
    doyle.py                    публикация 362 постов, check/setup/cleanup пинов, dry-run
    doyle-map.json              61 название из календаря -> id работы
    doyle-calendar.json         362 текста постов
    doyle_approve.py            расшифровка/одобрение/отзыв изданий vault
    daily.py, wells_daily.py ... общие MAX-API и другие читальни
  .github/workflows/
    doyle.yml                   cron-посты + ручные check/setup/cleanup
    doyle-approve.yml           ручное массовое одобрение изданий
    reading-queues.yml          офлайн-проверки очередей и vault
    reader-checks.yml ...       проверки Чехова/общего кода
  release/prepare.py            сборка релиза; guard_chekhov (в него добавлены исключения для docs/doyle и editorial/doyle*)
  DOYLE_READER.md               описание читальни
  doyle-docs/                   эта документация
```

## Границы и неизменяемое

- Читальни **Чехова, Уэллса, Кристи** и их каталоги/секреты не должны ломаться.
- Общий `docs/shared/reader-ui.js` и `docs/shared/reader-boot.js` не изменялись.
- В `docs/index.html` добавлен только блок маршрутизации `doyle`/`doyle_book_N` в существующий
  inline-скрипт `wells-route`; теги, ID и атрибуты Чехова не менялись (проверяется `SiteTags`).
- В `release/prepare.py::guard_chekhov` добавлены пропуски путей `docs/doyle/` и `editorial/doyle*`;
  вся защита каталога и тегов Чехова сохранена.
- Оригинальные `.fb2.zip` и `work/` в публичный репозиторий не входят.

## Поток данных

1. **Инвентаризация:** 629 исходных ссылок → 618 архивов скачано; точный дубль `528771` (= `66760`)
   исключён из каталога; 15 «коротких» файлов оказались двуязычными изданиями с таблицами.
2. **Парсинг FB2:** `work/extract_all.py` → `work/editions/<id>.json` с единым форматом блоков
   (`['p', text]`, `['h', level, text]`, `['li', ...]`, `['poem', ...]`, `['cite'|'epi'|'author'|'sub', text]`,
   `['table', [[ячейки...], ...]]`, `['br']`) и `toc`.
3. **Канонизация:** `work/rules.py` (16 разделов, канонические работы, алиасы, эвристики,
   списки журналов/антологий) + `work/build_catalog.py` → `work/catalog.json`.
4. **Публичные данные сайта:** `work/build_site.py` → `preview/docs/doyle/data/catalog.json` (v2)
   и копирование `work/wiki/NN.json` → `data/wiki/wNN.json` с атрибуцией.
5. **Vault:** `work/build_vault.py` шифрует все FB2-издания (кроме Викитеки) в `preview/vault/e/<id>.bin`.
6. **Одобрение:** `editorial/doyle_approve.py` (локально или в Actions) расшифровывает выбранные ID
   в `docs/doyle/data/editions/` и переводит издания в `status:"approved"`, `textPath:"data/editions/<id>.json"`.

## Деплой и окружение

- GitHub Pages настроен на ветку `main`, каталог `/docs` (legacy). Любой push в `main` с изменениями
  `docs/**` запускает `pages-build-deployment`; сайт обновляется обычно за 1–2 минуты.
- Локальный предпросмотр: любой статический HTTP-сервер в `preview/docs` (file:// не подойдёт из-за fetch JSON).
- Python 3.11, Node 26; для тестов — `playwright` (Python) + Chromium; для vault — `cryptography`
  (локально установлен, в Actions ставится при необходимости); для GitHub-секретов — `pynacl` (sealed box).
- GitHub API без `gh` CLI: `work/gh.py` использует `git credential fill`; токен не печатается.

## Маршруты читальни

| URL | Действие |
|---|---|
| `/doyle/` | каталог, раздел «Доступно» |
| `/doyle/?book=<workId>` | карточка работы; если есть читаемое издание — автозапуск первого/последнего |
| `/doyle/?book=<workId>&edition=<editionId>` | сразу открыть конкретное издание |
| `/doyle/?section=<id>` | открыть раздел/избранное/историю/прочитанные/весь каталог |
| `/doyle/#b<wikiIndex>` | легаси-ссылка старой читальни (редирект на `?book=…&edition=wNN`) |
| `/?startapp=doyle` / `?tgWebAppStartParam=doyle_book_<id>` | маршрут корневого приложения (MAX/Telegram start_param) → `/doyle/` |

Поддерживаемые источники start-параметра в `docs/index.html`: `WebAppStartParam` (query/hash),
`tgWebAppStartParam` (query/hash, Telegram), `start_param` внутри `WebAppData` и `tgWebAppData`,
`startapp`; формат `doyle` или `doyle_book_<id>` (зеркало `wells`). При редиректе hash
сохраняется, чтобы Telegram SDK в читалке получил launch-данные. `doyle/app.js` дополнительно
разбирает `startapp`/`tgWebAppStartParam`/`tgWebAppData.start_param`/`initDataUnsafe.start_param`
сам (fallback при прямом открытии `/doyle/`).

## Локальное хранилище читателя

Префикс `doyle-reader-v1:`:

- `favorites` — массив id работ;
- `read-v1` — массив id прочитанных;
- `history` — до 40 записей `{workId, editionId, title, editionTitle, pct, maxPct, ts}`;
- `pos:<editionId>` — `{top, pct, ts}`;
- `theme` (`light|paper|dark`), `font` (15–28), `line` (1.4–2.2).

Это независимо от ключей `christie-reader-v1:`, `wells-*`, чеховского хранилища.
