# 02 · Данные: архивы → каталог → сайт; Викитека

Все команды — из корня рабочей папки `new-chat-2/`, если не указано иное.
В консоли Windows PowerShell для корректного вывода кириллицы:

```powershell
$env:PYTHONIOENCODING='utf-8'; [Console]::OutputEncoding=[Text.Encoding]::UTF8
```

## 1. Инвентаризация и парсинг FB2

Исходники: `Doyle/Doyle.<id>.fb2.zip` (618 файлов), списки `Doyle/catalog-local.json`,
`Doyle/remaining.txt`, `Doyle/short.txt`, результаты проверки ссылок `verified.json`.

- `work/extract_all.py` распаковывает каждый архив в память, находит FB2 (в т.ч. внутри вложенных архивов),
  парсит XML (с устойчивостью к кодировкам), извлекает метаданные, аннотацию, переводчиков, год,
  последовательности, обложку, `toc` и блоки.
- Результат: `work/editions/<id>.json` (по одному на архив) и `work/meta.json`.
- Формат блоков единый для FB2 и Викитеки (см. [01](01-architecture.md#поток-данных)).
- Известные особенности:
  - `528771` — точный дубль `66760`, исключён из каталога;
  - 15 «коротких» архивов — двуязычные издания с параллельными таблицами (`<table>` с парами EN/RU);
    парсер сохраняет таблицу как `['table', [[ячейки...], ...]]`, ридер рендерит её в адаптивные карточки;
  - часть текстов — дореформенная орфография и украинские переводы (раздел `foreign`).

Проверка целостности распарсенных текстов: в каждом `work/editions/<id>.json` есть `norm_sha`, `chars`,
`n_blocks`, `n_headings`, `n_tables`.

## 2. Канонический каталог

`work/rules.py` — источник правды по классификации:

- `CATS` / `CAT_ORDER` — 16 разделов:
  `holmes` (Шерлок Холмс), `challenger` (Челленджер), `gerard` (Жерар), `history`, `fantastic`,
  `adventure`, `mystic`, `medical`, `stories`, `nonfiction`, `collections`, `other`,
  `journals`, `anthologies`, `foreign`, `otherauthors`;
- канонические работы и алиасы (`TITLE_TO_WORK`, нормализация через `_akey`: ё→е, пунктуация→пробел);
- `ANTHOLOGY_IDS`, `JOURNAL_SERIES` — какие издания считать антологиями/журналами;
- эвристики для сборников (`(и)`, `(из сборника)`), серий, языков.

`work/build_catalog.py` собирает `work/catalog.json`:

- **411 работ**, **690 изданий** (617 FB2 после удаления дубля + 73 Викитека);
- каждая работа: `id, key, title, original, category, year, description, aliases, available,
  readableCount, editions[]`;
- каждое издание: `id` (числовой id FB2 или `wNN` для Викитеки), `title`, `displayTitle`, `lang`,
  `chars`, `translator`, `status` (`wikisource|approved|vault`), `kind`, `textPath`, `readable`,
  `year`, `publisher`, источник/лицензия.

Распределение работ по разделам (последняя сборка):

```
holmes 66 · challenger 5 · gerard 2 · history 7 · fantastic 2 · adventure 7 · mystic 12
medical 7 · stories 169 · nonfiction 9 · collections 29 · other 4
journals 7 · anthologies 53 · foreign 32 · otherauthors 0
```

## 3. Викитека (73 издания)

- Список пар: `work/wikisource.json` (`[название, размер]`), URL страниц — в `verified.json`.
- `work/fetch_wiki.py` последовательно скачивает и парсит страницы Викитеки в блоки `work/wiki/NN.json`;
  устойчив к 429: 8 попыток, ожидание 20–160 c с учётом `Retry-After`, задержка 1.2 c между страницами;
  уже скачанные файлы пропускаются (можно перезапускать до полного успеха).
- Тексты распространяются по **CC BY-SA 4.0**; в карточке издания и в ридере сохраняются
  `sourceName=Викитека`, `sourceUrl`, `license`, переводчик.
- Часть изданий — украинские тексты и дореформенная орфография; это отражается в `lang` и названии.

## 4. Сборка сайта

```powershell
# после полного набора work/wiki/*.json и актуального work/catalog.json
python work\build_catalog.py     # пересобрать work/catalog.json из rules + editions + wiki-метаданных
python work\build_site.py        # сформировать preview/docs/doyle/data/
```

`build_site.py`:

- пишет `preview/docs/doyle/data/catalog.json` (версия схемы `2`, compact JSON, без пробелов);
- копирует `work/wiki/NN.json` → `preview/docs/doyle/data/wiki/wNN.json` с обёрткой-метаданными
  (`id, title, blocks, chars, source{...}`);
- для `wikisource` изданий выставляет `textPath: data/wiki/wNN.json`, `readable:true`;
- для `approved` — `data/editions/<id>.json`; для остальных — `textPath:null`, `readable:false`;
- пересчитывает `readableCount` и `available` работ;
- в конце печатает сводку `works / editions / readable` и распределение категорий.

Последняя подтверждённая сборка: `works 411`, `editions 690`, читаемых изданий **`135`**
(73 wiki + 62 FB2), читаемых работ **`97`**; `catalog.json` ≈ 606 КБ; 73 wiki-файла ≈ 10.8 МБ;
62 approved-файла `data/editions/` ≈ 14 МБ.

### Важно про повторную сборку после одобрений

`build_site.py` строит каталог из `work/catalog.json` и может **затереть** статусы `approved`,
которые выставил `doyle_approve.py` в `preview/docs/doyle/data/catalog.json`.

**Обновление от 01.01.2027:** мастер `work/catalog.json` синхронизирован с боевым каталогом
скриптом `work/sync_master_catalog.py` (статусы `approved`, порядок изданий, флаги работ),
поэтому повторный `python work/build_site.py` воспроизводит закоммиченный каталог
байт-в-байт (проверено: `git status` в `preview/` чистый). После каждой новой партии
одобрений, пожалуйста, снова запускайте `sync_master_catalog.py` и проверяйте сборку.

Если мастер по какой-то причине устарел, можно пересобрать каталог с нуля и заново применить
список одобренных ID (хранится в истории git: файлы `docs/doyle/data/editions/` и статусы
в каталоге) через `python editorial/doyle_approve.py --approve <список>` с ключом; либо
развивать `build_site.py`, чтобы он подхватывал существующие `data/editions/*.json`
(см. план в [03](03-vault-and-rights.md#возможные-улучшения)).

## 5. Откуда берутся описания и обложки

- Описания работ — из аннотаций FB2 и канонических текстов в `rules.py`/каталоге; для части сборников
  описание общее для серии.
- Обложки FB2 извлекались парсером (`cover`), но в публичный каталог и vault они сейчас не входят
  (в `work/editions/*.json` есть метаданные об изображениях; сами картинки — в исходных архивах).
- Брендовая иллюстрация для OG-карточки: `doyle.png` (1254×1254), из неё `work/make_og.py`
  собирает `preview/docs/doyle/og.jpg` (1200×630, ≈170 КБ) с типографикой.
