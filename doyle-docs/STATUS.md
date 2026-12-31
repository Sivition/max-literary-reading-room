# STATUS · Текущее состояние и следующие шаги

Обновлено: 31.12.2026, ~18:20 МСК. HEAD `main`: **`f5631ec`**.
Это копия операционного состояния; расширенная версия для передачи в новый чат —
`STATE_DOYLE.md` в корне рабочей папки (вне git).

## Готово и проверено

- Новая читальня Дойла задеплоена: <https://sivition.github.io/max-literary-reading-room/doyle/>.
- Каталог 411 работ / 690 изданий; 73 издания Викитеки (64 работы) читаются; 617 FB2 — в vault.
- Функциональные тесты `work/test_reader.py`, vault-тесты `test_approve.py` /
  `test_approved_reader.py`, боевой `test_live.py` — **все PASS**; CI (reading-queues,
  reader-checks, Pages) зелёные.
- Vault (AES-256-GCM+gzip, 617 блобов ≈115 МБ) и секрет `DOYLE_VAULT_KEY` работают;
  approval workflow с подтверждением `publish` готов к массовой публикации.
- Очередь 362 постов (01.01–30.06.2027, 10:00/19:00 МСК) полностью сопоставлена с каталогом
  (`editorial/doyle-map.json`, 61 работа); dry-run проходит; cron в `.github/workflows/doyle.yml`.
- Корневой маршрут `doyle` / `doyle_book_<id>` в `docs/index.html` работает (проверено с
  `?startapp=`, `?WebAppStartParam=` и старой ссылкой `#b2`).
- **MAX-закреп обновлён и верифицирован:** сообщение
  `mid.ffffb476c8369aa301a2ccab758d10a2`, кнопки `doyle` и `doyle_book_1`
  (прогоны `52988698409`, `52989970621`).
- Документация собрана в `doyle-docs/` (этот каталог) + `DOYLE_READER.md`.

## Блокер Telegram (нужно действие владельца)

Бот `@ChehovReadingRoomBot` в канале `-1005772785233` имеет только `can_post_messages=true`;
`can_edit_messages=false`, `can_delete_messages=false`, pin недоступен (ошибки 400).

1. Telegram → канал «Книги Артура Конан Дойла» → Администраторы → `@ChehovReadingRoomBot`:
   включить **«Редактирование сообщений»** и **«Удаление сообщений»** (и «Закрепление», если отдельно).
2. Actions → **Doyle Telegram and MAX** → Run workflow: `mode=setup`, `platform=tg`.
   Скрипт обновит старый пин (message_id **4**) на новый текст с URL-кнопками и верифицирует.
3. Если в ленте есть дубликат нового пина от 14:32 UTC (вероятно message_id **6**;
   message_id 5 — служебный пин-сервис): `mode=cleanup-tg`, `platform=tg`, `ids=6`,
   либо удалить вручную.
4. Проверить `mode=check`, `platform=tg` (в логе — права, пин и последние update).

До выдачи прав setup TG ничего не отправляет (preflight-блокировка).

## Главная продуктовая проблема: UX не совпадает с Честовым/Кристи

Пользователь 31.12 вечером: «не так как Агата Кристи или Чехов открывается; не читальня,
а ссылка на GitHub». Проверка показала, что ссылки и тексты работают; отставание —
в визуальном языке и компоновке (своя панель вместо общего ReaderUI, нет титул-разворота
как у Чехова, экран изданий проще, чем у Кристи).

**Следующая итерация — выравнивание по `agatha-christie-reader`** (клон-референс:
`work/christie/`; скриншоты `work/ref_*.png`). Пошаговый план —
[04-reader-frontend.md](04-reader-frontend.md#план-выравнивания-с-чеховым-и-кристи).
После редизайна обновить селекторы `work/test_reader.py` и сделать сравнительные скриншоты.

## Что ещё осталось

- После проверки прав владельцем — одобрить первую партию FB2 (кандидаты: `work:2` Знак четырёх,
  `work:51` Долина страха, `work:31` Пляшущие человечки, `work:3` Пять зёрнышек и др. —
  полный список pending из dry-run).
- Проверить реальное открытие в iOS/Android-клиентах MAX и Telegram.
- При правках `app.js/styles.css` повышать `?v=N` в `docs/doyle/index.html`.
- Сделать резервную копию `work/vault.key` вне рабочей папки.
- Старый `editorial/check_doyle_local.py` (untracked) — ранний помощник, заменён `doyle.py`;
  можно удалить.
- Не трогать `room/`, `wells/`, читальни Чехова/Уэллса/Кристи и их секреты.

## Ключевые идентификаторы

- Репозиторий: <https://github.com/Sivition/max-literary-reading-room>
- Сайт: <https://sivition.github.io/max-literary-reading-room/doyle/>
- MAX-канал: `-83052718548317`; TG-канал: `-1005772785233`
- MAX-бот: `se1000000160_bot` (user_id 636667040); TG-бот: `@ChehovReadingRoomBot` (id 9045585910)
- Старый TG-пин: message_id 4; сервисное сообщение: 5; вероятный дубликат: 6
- MAX-пин: `mid.ffffb476c8369aa301a2ccab758d10a2`
- Важные прогоны Actions: `52982289718` (первый setup, failure → разбор),
  `52985656703`/`52986610955`/`52989970621`/`52991634802` (check), `52988698409` (MAX setup success)
