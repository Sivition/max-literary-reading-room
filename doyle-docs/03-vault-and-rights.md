# 03 · Vault и массовое одобрение изданий

## Правовая модель

- Пользователь (владелец репозитория и каналов) самостоятельно проверяет авторские права.
- До подтверждения права публикации тексты FB2 **не лежат в открытом виде** в репозитории и на Pages.
- В открытом доступе только 73 текста Викитеки (CC BY-SA 4.0) с указанием источника и переводчика.
- Оригинальные `.fb2.zip` (≈592 МБ) и распарсенные `work/editions/*.json` (≈811 МБ) остаются
  локально у владельца и в git не входят.
- Клиентская веб-читалка не может гарантировать защиту от копирования; приняты разумные меры:
  отсутствие кнопок скачивания, `protect_content` в Telegram, шифрование vault.

## Формат vault

Каталог `preview/vault/` закоммичен в публичный репозиторий, но содержит только шифртекст:

```
vault/
  README.md
  index.json              # версия, алгоритм, {editionId: {bytes, sha256, work}}
  e/<editionId>.bin       # одно издание
```

Формат файла:

```
b'DVA1' (4 байта) || nonce (12 байт) || AES-256-GCM ciphertext+tag
```

Внутри после расшифровки и `gzip` — JSON:

```json
{"id":"838053","title":"...","lang":"ru","translator":"...","chars":560177,
 "blocks":[...], "toc":[[level,title,blockIndex], ...]}
```

- Ключ — 32 случайных байта в base64 (44 символа с `=`).
- Локально: `work/vault.key` (вне git).
- В GitHub Actions: секрет репозитория **`DOYLE_VAULT_KEY`** (установлен 31.12.2026 через
  GitHub sealed-box API с использованием `pynacl`; см. `work/set_vault_secret.py`).
- Шифртекст без ключа — случайные байты; целостность каждого блоба проверяется по SHA-256 из `index.json`.
- Суммарный размер vault ≈ **115 МБ** (617 файлов; сжатие gzip level 6 до шифрования).

## Сборка vault (только локально, при добавлении новых архивов)

```powershell
$env:PYTHONIOENCODING='utf-8'
python work\build_vault.py
```

Скрипт идемпотентен: уже собранные и совпадающие по размеру блобы пропускаются; `index.json`
перезаписывается по итогам. Ключ берётся из `work/vault.key`, либо из `DOYLE_VAULT_KEY`,
либо генерируется новый (и тогда нужно обновить секрет GitHub!).

## Массовое одобрение через GitHub (основной путь)

**Actions → Doyle vault approval → Run workflow:**

- `approve` — что опубликовать; поддерживаются:
  - конкретные ID изданий через запятую: `838053,547480`;
  - числовые диапазоны ID: `838000-838010` (фильтр по числовому ID vault);
  - все издания работы: `work:2` (можно несколько токенов через запятую);
  - служебное слово `approved` — уже одобренные (для повторной записи файлов);
- `revoke` — отозвать издания обратно в vault (те же токены);
- `confirm` — обязательно ввести ровно `publish`.

Что делает workflow (`.github/workflows/doyle-approve.yml`):

1. checkout с сохранением credentials (нужен push);
2. при необходимости ставит `cryptography`;
3. запускает `editorial/doyle_approve.py` с `DOYLE_VAULT_KEY`;
4. валидирует каталог и все читаемые файлы (схема, `textPath`, блоки, счётчики);
5. коммитит изменения только в `docs/doyle/data` и пушит в `main` (от имени github-actions[bot]);
6. Pages автоматически переопубликует сайт.

Конкуррентные запуски сериализуются группой `doyle-vault-approval`.

## Локальное одобрение/отзыв

```powershell
$env:DOYLE_VAULT_KEY = (Get-Content work\vault.key).Trim()
cd preview

python editorial\doyle_approve.py --list                     # статус vault и одобренных
python editorial\doyle_approve.py --approve 838053           # одно издание
python editorial\doyle_approve.py --approve work:2            # все издания работы 2
python editorial\doyle_approve.py --approve 838000-838010    # диапазон
python editorial\doyle_approve.py --revoke 838053            # отозвать
```

Поведение `doyle_approve.py`:

- перед расшифровкой проверяет SHA-256 блоба и магические байты;
- неверный ключ → аккуратная ошибка, каталог не меняется;
- пишет `docs/doyle/data/editions/<id>.json` в compact-JSON (blocks + toc + метаданные);
- в `catalog.json` меняет статус/`textPath`/`readable`, затем пересчитывает
  `readableCount` и `available` у всех работ;
- approve идемпотентен; revoke удаляет файл и возвращает `status:"vault"`, `textPath:null`;
- издания Викитеки (`status:"wikisource"`) revoke через этот скрипт запрещён.

## Что уже проверено

- `work/test_approve.py`: approve `838053` и `work:2` (3 издания), повторный approve,
  `--list`, revoke `work:2`, побайтовая идентичность `catalog.json` после цикла approve→revoke,
  отказ при неверном ключе.
- `work/test_approved_reader.py`: после approve в браузере открываются обычное FB2
  (2702 блока, TOC 91, переход по главе) и двуязычное табличное издание `435219`
  (593 строки/1186 ячеек), мобильный вид без горизонтального скролла; после revoke каталог чист.

## Возможные улучшения

- Сохранять в `catalog.json` отдельный список `approvedEditionIds`, чтобы `build_site.py`
  автоматически восстанавливал статусы после полной пересборки.
- Добавить в approval workflow опцию `dry-run` без коммита.
- Хранить обложки одобренных изданий в `data/editions/<id>.jpg` и показывать их в карточке.
- Рассмотреть отдельный приватный репозиторий vault, если размер основного станет неудобен
  (сейчас ≈150 МБ всего — в пределах нормы GitHub).
