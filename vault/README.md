# Закрытое хранилище изданий Дойла (`vault/`)

В этом каталоге лежат **зашифрованные** тексты FB2-изданий (617 изданий), права на
публикацию которых ещё не подтверждены. В открытом доступе находятся только тексты
Викитеки (73 издания, CC BY-SA 4.0) в `docs/doyle/data/wiki/`.

## Формат

- `index.json` — список изданий: размер и SHA-256 каждого файла, привязка к работе каталога.
- `e/<editionId>.bin` — один файл на издание:
  `b'DVA1' + nonce(12) + AES-256-GCM(gzip(json payload))`;
  payload: `{id, title, lang, translator, chars, blocks, toc}`.
- Ключ — 32 случайных байта в base64. В репозитории ключа **нет**.
  - Локально: `../work/vault.key` (рабочая папка сборки, вне git).
  - В GitHub: секрет `DOYLE_VAULT_KEY`.

Зашифрованные файлы можно хранить в публичном репозитории: без ключа это случайные байты.
Оригинальные `.fb2.zip`-архивы (592 МБ) в репозиторий не входят и остаются только у владельца.

## Массовое разрешение публикации

Публикация выбранных изданий выполняется вручную владельцем через GitHub Actions:
**Actions → Doyle vault approval → Run workflow**:

- `approve` — список ID изданий: `838053`, диапазоны `838000-838010`, все издания работы `work:2`;
  можно комбинировать через запятую;
- `revoke` — отозвать издания обратно в хранилище;
- `confirm` — обязательно ввести `publish`.

Workflow расшифровывает выбранные блобы в `docs/doyle/data/editions/<id>.json`,
переводит издания в статус `approved` в `docs/doyle/data/catalog.json`, проверяет
целостность каталога и коммитит изменения в `main`. После этого GitHub Pages
переопубликует читальню, и издания становятся доступны в ней.

То же самое локально (ключ в `work/vault.key`):

```powershell
$env:DOYLE_VAULT_KEY = (Get-Content ..\work\vault.key)
python editorial/doyle_approve.py --list
python editorial/doyle_approve.py --approve 838053,work:2
python editorial/doyle_approve.py --revoke 838053
```

Сборка хранилища из `work/editions/*.json` (только локально, при добавлении новых архивов):

```powershell
python ..\work\build_vault.py
```

Скрипт идемпотентен: уже собранные блобы пропускаются.
