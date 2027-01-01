# 06 · GitHub Actions, секреты, деплой

## Workflows, относящиеся к Дойлу

| Файл | Триггеры | Что делает |
|---|---|---|
| `.github/workflows/doyle.yml` | `schedule: 0 7 * * *`, `0 16 * * *` UTC; `workflow_dispatch` (inputs `mode`, `platform`, `ids`) | Матрица `max`/`tg`: cron — публикация слота; dispatch — `check`/`setup`/`cleanup-tg`/`publish` (ручная отправка поста по индексу очереди в `ids`). На push **не** запускается (изменено после первого неудачного прогона, чтобы push не мутировал каналы) |
| `.github/workflows/doyle-approve.yml` | только `workflow_dispatch` (inputs `approve`, `revoke`, `confirm`) | Расшифровка vault, запись `data/editions/`, валидация каталога, коммит и push в `main` |
| `.github/workflows/reading-queues.yml` | push по `editorial/*.py`, `doyle-calendar.json`, этому workflow и `docs/data/daily-calendar.json`; dispatch | `py_compile`, dry-run `doyle.py`, проверка 362/61/vault 617, чеховских воскресений |
| `.github/workflows/reader-checks.yml` | push с `docs/**` | Проверки чеховского `docs/app.js`, ID, каталога, SW (не проверяет `docs/doyle/app.js`, но и не мешает) |
| `.github/workflows/reader-platform-checks.yml` | изменения runtime | Сборка/проверка общего reader-runtime |
| `pages-build-deployment` (динамический) | любой push в `main` с `docs/**` | Сборка и публикация GitHub Pages из `/docs` |

Остальные workflow (`chekhov-daily`, `tg-channels`, `wells-max`, `max-chat-control`,
`shared-reader-release`, `sync-publication`, `chekhov-migration-inventory`, `chekhov-phone-preview`,
`draft-shared-reader-checks`) к Дойлу отношения не имеют и не должны ломаться.

## Секреты репозитория

Проверено через API 31.12.2026:

- `MAX_BOT_TOKEN` — токен MAX-бота `se1000000160_bot` (используется и для Чехова/Уэллса/Дойла);
- `TG_CHEKHOV_BOT_TOKEN` — токен `@ChehovReadingRoomBot` (используется для TG-каналов Чехова и Дойла);
- `DOYLE_VAULT_KEY` — base64-строка из 44 символов (32 байта после декодирования), ключ vault;
  добавлен скриптом `work/set_vault_secret.py` через
  `PUT /repos/.../actions/secrets/DOYLE_VAULT_KEY` с sealed-box (`pynacl` + публичный ключ Actions).
  **Секрет должен быть текстом base64, а не сырыми байтами:** бинарное значение вызывает
  `startup_failure` workflow с аннотацией «not properly UTF-8 encoded» (прогон `53160668195`).

Локально токенов ботов нет. GitHub-токен для API-скриптов (`work/gh.py`) берётся из
`git credential fill` (тот же credential helper, что и для push); он не печатается в лог.

### Ротация `DOYLE_VAULT_KEY`

1. Сгенерировать новый ключ: `python -c "import os,base64;print(base64.b64encode(os.urandom(32)).decode())"`.
2. Перешифровать vault новым ключом (при необходимости пересобрать блобы: старые блобы
   расшифровываются старым ключом и шифруются новым; проще пересобрать `work/build_vault.py`
   с новым `work/vault.key` из `work/editions`).
3. Обновить секрет через тот же sealed-box запрос или в UI: Settings → Secrets and variables → Actions.
4. Обновить локальный `work/vault.key`.

## Деплой

- Pages: source = branch `main`, folder `/docs` (legacy, не GitHub Actions deployment).
- Кэш: HTML обычно переваливается быстро; у статики `?v=N` для `app.js`/`styles.css`.
  После правок фронтенда повышайте версию в `docs/doyle/index.html` (`styles.css?v=N`, `app.js?v=N`).
- Дойл не использует `docs/sw.js` (чеховский SW имеет scope всего `/`, но его fetch-handler
  отвечает только на навигации к корню/`index.html` и на свои кэшированные ассеты; запросы
  `/doyle/...` проходят в сеть без перехвата).

## Права workflow

- `doyle.yml`: `permissions: contents: read`; секреты передаются условно
  (`MAX_BOT_TOKEN` только для matrix=max, `TG_CHEKHOV_BOT_TOKEN` только для tg).
- `doyle-approve.yml`: `permissions: contents: write`; коммит и push выполняются
  с сохранённым checkout-токеном (`persist-credentials` по умолчанию).
- Конкурентные группы: `doyle-publications` (посты/пины), `doyle-vault-approval` (одобрения).

## Как запустить workflow вручную через API

```powershell
# mode: check | setup | cleanup-tg | publish ; platform: all | max | tg
python work\dispatch.py check all
python work\dispatch.py setup max
python work\dispatch.py cleanup-tg tg 6
python work\dispatch.py publish tg 0     # ручная отправка поста 0 очереди в TG (и max 0 / all 0)
```

`work/dispatch.py` вызывает `POST /actions/workflows/doyle.yml/dispatches` с `ref=main` и `inputs`.
Логи прогона: `python work/wait_run.py <runId>` (скачивает zip логов и печатает ключевые шаги),
либо `python work/runs.py` (последние прогоны).
