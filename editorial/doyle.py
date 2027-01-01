"""Doyle reading-room posts: daily questions (10:00 / 19:00 MSK) with links/buttons.

Modes (selected by environment):
  EVENT=schedule                     publish the calendar post for the current slot;
  EVENT=workflow_dispatch, MODE=check   read-only inspection of channels and pins;
  EVENT=workflow_dispatch, MODE=setup   reconcile pinned messages (edit/reuse/pin);
  anything else (push, local)        offline dry-run validation, no network.
"""
import os, json, re, sys, time, datetime as dt, urllib.request as u, urllib.error as ue
from pathlib import Path
from daily import api, moscow, app_button, keyboard, button_payloads

env = os.environ
ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://sivition.github.io/max-literary-reading-room/doyle/'
TG_CHAT = -1005772785233
MAX_CHAT = -83052718548317
CHANNEL_TITLE = 'Книги Артура Конан Дойла'
SIGNATURE = 'Читальня Артура Конан Дойла'
TG_BOT = 'chehovreadingroombot'
# Doyle has its own named Direct Link Mini App (BotFather /newapp, short name "doyle",
# URL .../max-literary-reading-room/doyle/). The bot's Main Mini App is the Chekhov
# reader at a different host, so the shared ?startapp= link would open Chekhov.
TG_APP = 'https://t.me/' + TG_BOT + '/doyle'
MAX_BOT = 'se1000000160_bot'


def tg_app_url(payload=None):
    """Telegram Mini App link: opens the Doyle named mini app inside Telegram."""
    return TG_APP + ('?startapp=' + payload if payload else '')


def tg(method, **data):
    req = u.Request('https://api.telegram.org/bot' + env['TG_TOKEN'] + '/' + method,
                    json.dumps(data).encode(), {'Content-Type': 'application/json'})
    try:
        with u.urlopen(req, timeout=25) as f:
            res = json.load(f)
        if not res.get('ok'):
            raise SystemExit('Telegram ' + method + ' ' + str(res.get('description', 'error'))[:200])
        return res['result']
    except ue.HTTPError as e:
        body = ''
        try:
            body = e.read().decode('utf-8', 'replace')[:300]
        except Exception:
            pass
        raise SystemExit(f'Telegram {method} HTTP {e.code}: {body}') from None
    except SystemExit:
        raise
    except Exception as e:
        raise SystemExit('Telegram ' + method + ' ' + str(getattr(e, 'code', 'network failure'))) from None


def load_catalog():
    data = json.loads((ROOT / 'docs/doyle/data/catalog.json').read_text(encoding='utf8'))
    return {w['id']: w for w in data['works']}


def load_map():
    return json.loads((ROOT / 'editorial/doyle-map.json').read_text(encoding='utf8'))['titles']


def load_posts():
    posts = json.loads((ROOT / 'editorial/doyle-calendar.json').read_text(encoding='utf8'))
    assert len(posts) == len(set(posts)) == 362
    assert all(0 < len(p) < 4096 for p in posts)
    return posts


def resolve(posts, titles, i):
    """Catalogue work id for post i: quoted title, or the next titled post for riddle posts."""
    j = i
    while j < len(posts):
        m = re.match(r'[^\n]*?«([^»]+)»', posts[j])
        if m:
            t = m.group(1)
            if t not in titles:
                raise SystemExit(f'Post {j}: title {t!r} is not mapped in doyle-map.json')
            return titles[t]
        j += 1
    raise SystemExit(f'Post {i}: cannot resolve a work')


def scheduled_index(now, cron):
    """Calendar index of the post a (possibly delayed) GitHub schedule run should publish, or None.

    GitHub Actions cron in this repo is often delayed by hours. A delayed run on the same
    Moscow day still delivers its slot (like telegram_daily.py). An evening run that crosses
    Moscow midnight (16:00 UTC + 3:00 = 19:00 MSK, delays over 5 hours) still belongs to the
    previous day's evening slot.
    """
    slots = {'0 7 * * *': 0, '0 16 * * *': 1}
    if cron not in slots:
        raise SystemExit('Unknown schedule: ' + str(cron))
    slot = slots[cron]
    day = (now.date() - dt.date(2027, 1, 1)).days
    if now.hour < 10 and slot == 1:
        day -= 1
        ready = True
    else:
        ready = now.hour >= 10 + 9 * slot
    if not ready or not 0 <= day < 181:
        return None
    return 2 * day + slot


def publish_index(raw, total):
    """Queue index for the manual publish mode (workflow input `ids`), validated."""
    raw = (raw or '').strip()
    if not raw.isdigit():
        raise SystemExit('publish: set workflow input ids to the queue post index (0..%d)' % (total - 1))
    i = int(raw)
    if not 0 <= i < total:
        raise SystemExit('publish: post index %d is out of range 0..%d' % (i, total - 1))
    return i


def readable_edition(work):
    return next((e for e in work['editions'] if e.get('readable') and e.get('textPath')), None)


def work_url(work):
    url = f"{BASE}?book={work['id']}"
    e = readable_edition(work)
    if e:
        url += '&edition=' + str(e['id'])
    return url


def tg_markup(work):
    # The button opens the Doyle named Direct Link Mini App
    # (t.me/<bot>/doyle?startapp=doyle_book_<id>), not the raw GitHub Pages URL.
    # The Doyle app reads tgWebAppStartParam and opens ?book=<id>.
    return {'inline_keyboard': [[{'text': 'Читать' if work['available'] else 'В каталоге',
                                  'url': tg_app_url(f"doyle_book_{work['id']}")}]]}


def max_buttons(work):
    return [keyboard(app_button('Читать в MAX' if work['available'] else 'В каталоге',
                                f"doyle_book_{work['id']}"))]


def check_channels(platform):
    # Hard checks are IDs/type/bot identity; the display title is only reported
    # because the owner can rename the channel at any time.
    if platform == 'tg':
        info = tg('getChat', chat_id=TG_CHAT)
        assert info['id'] == TG_CHAT and info['type'] == 'channel', info
        me = tg('getMe')
        assert me['username'].lower() == TG_BOT, me.get('username')
        if info.get('title') != CHANNEL_TITLE:
            print('Telegram channel title differs from expected:', repr(info.get('title')),
                  'expected', repr(CHANNEL_TITLE))
        return info
    info = api('GET', f'/chats/{MAX_CHAT}')
    assert info['chat_id'] == MAX_CHAT and info['type'] == 'channel', info
    me = api('GET', '/me')
    assert me['username'] == MAX_BOT, me.get('username')
    if info.get('title') != CHANNEL_TITLE:
        print('MAX channel title differs from expected:', repr(info.get('title')),
              'expected', repr(CHANNEL_TITLE))
    return info


def publish(platform, body, work):
    check_channels(platform)
    if platform == 'tg':
        me = tg('getMe')
        if me.get('has_main_web_app') is not True:
            raise SystemExit('Telegram publish blocked: @' + str(me.get('username')) +
                             ' has no Main Mini App (has_main_web_app != true), so t.me/<bot>?startapp buttons would not open the reader.')
        res = tg('sendMessage', chat_id=TG_CHAT, text=body, protect_content=True,
                 reply_markup=tg_markup(work))
        assert res.get('message_id')
        print('Telegram sent', res['message_id'], 'work', work['id'])
    else:
        if any(m.get('body', {}).get('text') == body
               for m in api('GET', '/messages', chat_id=MAX_CHAT, count=20)['messages']):
            print('MAX: already sent')
            return
        payload = {'text': body, 'attachments': max_buttons(work), 'disable_link_preview': True}
        res = api('POST', '/messages', payload, chat_id=MAX_CHAT)['message']
        payloads = button_payloads(res)
        if f"doyle_book_{work['id']}" not in payloads:
            raise SystemExit(f"MAX message {res.get('body', {}).get('mid')} has unexpected buttons: {sorted(payloads)}")
        print('MAX sent', res['body']['mid'], 'work', work['id'])


PIN_TEXT = ("Читальня Артура Конан Дойла\n\n"
            "Шерлок Холмс, профессор Челленджер, бригадир Жерар, исторические романы, рассказы и публицистика — в одном приложении.\n\n"
            "Уже открыты для чтения 73 издания из Викитеки. В читальне есть поиск, избранное, история, оглавление, выбор перевода, размер шрифта, три темы и продолжение с последнего места.\n\n"
            "Каждый день в 10:00 — рассказ или глава, в 19:00 — подсказка и вопрос к тексту.")


def is_ours(text):
    # Old pins may start with an emoji (e.g. "🔎 Читальня ..."), so use containment.
    return SIGNATURE in (text or '')


def pin_work(catalog):
    return catalog.get(1) or next(w for w in catalog.values() if w['available'])


def max_pin_payload(catalog):
    w = pin_work(catalog)
    payload = {'text': PIN_TEXT,
               'attachments': [keyboard(app_button('Открыть читальню', 'doyle'),
                                        app_button(f"Читать «{w['title']}»", f"doyle_book_{w['id']}"))],
               'disable_link_preview': True}
    expected = {'doyle', f"doyle_book_{w['id']}"}
    return w, payload, expected


def max_pin_state():
    pinned = (api('GET', f'/chats/{MAX_CHAT}/pin').get('message') or {})
    return pinned


def max_message_summary(m):
    body = m.get('body', {})
    return {'mid': body.get('mid'), 'text': (body.get('text') or '')[:80].replace('\n', ' / '),
            'payloads': sorted(button_payloads(m))}


def check_state(platform, catalog):
    """Read-only dump used by MODE=check."""
    info = check_channels(platform)
    if platform == 'tg':
        me = tg('getMe')
        print('TG chat:', info.get('id'), repr(info.get('title')), info.get('type'), 'bot', me.get('username'), me.get('id'),
              'has_main_web_app', me.get('has_main_web_app'))
        try:
            admins = tg('getChatAdministrators', chat_id=TG_CHAT)
            for a in admins:
                if a.get('user', {}).get('is_bot'):
                    print('TG bot admin rights:', json.dumps({k: a.get(k) for k in
                          ('status', 'can_post_messages', 'can_edit_messages', 'can_delete_messages',
                           'can_pin_messages', 'can_promote_members')}, ensure_ascii=False))
        except SystemExit as e:
            print('TG administrators unavailable:', e)
        pin = info.get('pinned_message') or {}
        print('TG pinned:', json.dumps({
            'message_id': pin.get('message_id'),
            'from': (pin.get('from') or {}).get('username') or (pin.get('from') or {}).get('id'),
            'text_head': (pin.get('text') or '')[:160].replace('\n', ' / '),
            'urls': [b.get('url') for row in ((pin.get('reply_markup') or {}).get('inline_keyboard') or []) for b in row],
        }, ensure_ascii=False))
        try:
            updates = tg('getUpdates', timeout=0, limit=100)
            posts = [u.get('channel_post') or u.get('edited_channel_post') for u in updates]
            posts = [p for p in posts if p and p.get('chat', {}).get('id') == TG_CHAT]
            print('TG pending channel posts in getUpdates:', len(posts))
            for u in updates[-10:]:
                print('  TG update:', json.dumps(u, ensure_ascii=False)[:700])
        except SystemExit as e:
            print('TG getUpdates unavailable:', e)
        return
    print('MAX chat:', info.get('chat_id'), repr(info.get('title')), info.get('type'))
    try:
        member = api('GET', f'/chats/{MAX_CHAT}/members/me')
        print('MAX bot membership:', json.dumps({k: member.get(k) for k in
              ('user_id', 'is_admin', 'is_owner', 'permissions')}, ensure_ascii=False))
    except SystemExit as e:
        print('MAX membership unavailable:', e)
    pin = max_pin_state()
    print('MAX pinned full:', json.dumps(pin, ensure_ascii=False)[:2200])
    msgs = api('GET', '/messages', chat_id=MAX_CHAT, count=20)['messages']
    print('MAX last messages:')
    for m in msgs:
        print('  ', json.dumps(max_message_summary(m), ensure_ascii=False))


def setup_max(catalog):
    check_channels('max')
    w, payload, expected = max_pin_payload(catalog)
    path = f'/chats/{MAX_CHAT}/pin'

    def matches(m):
        return bool(m) and m.get('body', {}).get('text') == PIN_TEXT and button_payloads(m) == expected

    member = api('GET', f'/chats/{MAX_CHAT}/members/me')
    perms = set(member.get('permissions') or [])
    can_edit = 'post_edit_delete_message' in perms
    print('MAX permissions:', sorted(perms), 'can_edit:', can_edit)

    pinned = max_pin_state()
    if matches(pinned):
        print('MAX pinned message is up to date:', pinned['body']['mid'])
        return

    target_mid = None
    # 1) With edit rights, update the current pin in place (or an older signature message).
    if can_edit:
        candidate = pinned if is_ours(pinned.get('body', {}).get('text')) else None
        if candidate is None:
            for m in api('GET', '/messages', chat_id=MAX_CHAT, count=50)['messages']:
                if is_ours(m.get('body', {}).get('text')):
                    candidate = m
                    break
        if candidate:
            mid = candidate['body']['mid']
            try:
                resp = api('PUT', '/messages', payload, message_id=mid)
                print('MAX: edit response:', json.dumps(resp, ensure_ascii=False)[:300])
                time.sleep(2)
                if matches(max_pin_state()) or (max_pin_state().get('body', {}).get('mid') == mid
                                                and (max_pin_state().get('body', {}).get('text') == PIN_TEXT)):
                    target_mid = mid
                    print('MAX: edited message in place', mid)
            except SystemExit as e:
                print('MAX: edit failed, will post a new pin:', e)

    # 2) Reuse an already-correct message (e.g. a previous run posted it but failed to pin).
    if target_mid is None:
        for m in api('GET', '/messages', chat_id=MAX_CHAT, count=50)['messages']:
            if matches(m):
                target_mid = m['body']['mid']
                print('MAX: found an already-correct message', target_mid)
                break

    # 3) Post a fresh message (works with write+pin rights even without edit rights).
    if target_mid is None:
        sent = api('POST', '/messages', payload, chat_id=MAX_CHAT)['message']
        target_mid = sent['body']['mid']
        print('MAX: posted new pin message', target_mid)

    # Make sure the chosen message is the pinned one (pin replaces the previous channel pin).
    current_pin = max_pin_state().get('body', {}).get('mid')
    if current_pin != target_mid:
        api('PUT', path, {'message_id': target_mid})
        print('MAX: pinned message', target_mid)
    # Verification with retries (pin propagation can lag).
    last = None
    for attempt in range(6):
        time.sleep(2)
        verified = max_pin_state()
        last = verified
        if verified.get('body', {}).get('mid') == target_mid and matches(verified):
            print('MAX pinned message verified:', target_mid)
            return
    raise SystemExit('MAX pin verification failed: ' + json.dumps(max_message_summary(last or {}), ensure_ascii=False))


def tg_bot_rights():
    me = tg('getMe')
    for a in tg('getChatAdministrators', chat_id=TG_CHAT):
        if a.get('user', {}).get('id') == me['id']:
            return a
    return {}


def setup_tg(catalog):
    info = check_channels('tg')
    me = tg('getMe')
    if me.get('has_main_web_app') is not True:
        raise SystemExit(
            'TG_SETUP_BLOCKED: у бота @' + TG_BOT + ' нет Main Mini App (has_main_web_app != true). '
            'Кнопки используют именное приложение t.me/' + TG_BOT + '/doyle (BotFather /newapp, '
            'URL .../max-literary-reading-room/doyle/), но для t.me-ссылок требуется и основной Mini App бота. '
            'Проверьте настройки в @BotFather и повторите запуск. Сообщения не отправлялись.')
    rights = tg_bot_rights()
    if not rights.get('can_edit_messages'):
        raise SystemExit(
            'TG_SETUP_BLOCKED: у бота нет права «Редактирование сообщений» в канале '
            '(в Telegram для каналов это право также разрешает закрепление). '
            'Откройте канал → Администраторы → @' + TG_BOT +
            ' → включите «Редактирование сообщений» (и при необходимости «Удаление сообщений»), '
            'затем снова запустите workflow с mode=setup. Сообщения не отправлялись.')
    w = pin_work(catalog)
    app_url = tg_app_url('doyle')
    book_url = tg_app_url(f"doyle_book_{w['id']}")
    markup = {'inline_keyboard': [[{'text': 'Открыть читальню', 'url': app_url},
                                   {'text': f"Читать «{w['title']}»", 'url': book_url}]]}

    def same(m):
        if not m or m.get('text') != PIN_TEXT:
            return False
        rows = (m.get('reply_markup') or {}).get('inline_keyboard') or []
        urls = [b.get('url') for row in rows for b in row]
        return urls == [app_url, book_url]

    def ours(m):
        return bool(m) and is_ours(m.get('text'))

    pin = info.get('pinned_message') or {}
    if same(pin):
        print('Telegram pinned message is up to date:', pin.get('message_id'))
        return
    target = None
    old_pin_mid = pin.get('message_id') if pin else None
    if old_pin_mid and ours(pin):
        try:
            if pin.get('text') == PIN_TEXT:
                tg('editMessageReplyMarkup', chat_id=TG_CHAT, message_id=old_pin_mid, reply_markup=markup)
            else:
                tg('editMessageText', chat_id=TG_CHAT, message_id=old_pin_mid, text=PIN_TEXT,
                   reply_markup=markup, disable_web_page_preview=True)
            target = old_pin_mid
            print('Telegram: edited existing pin', target)
        except SystemExit as e:
            print('Telegram: cannot edit pinned message, posting a new one:', e)
            target = None
    if target is None:
        sent = tg('sendMessage', chat_id=TG_CHAT, text=PIN_TEXT, reply_markup=markup,
                  protect_content=True, disable_web_page_preview=True)
        target = sent['message_id']
        print('Telegram: sent new pin candidate', target)
        try:
            tg('pinChatMessage', chat_id=TG_CHAT, message_id=target, disable_notification=True)
        except SystemExit as e:
            raise SystemExit(
                f'Не удалось закрепить сообщение {target} в Telegram-канале. '
                'Проверьте, что боту выданы права администратора «Закрепление сообщений» (Pin messages). '
                f'Исходная ошибка: {e}') from None
        if old_pin_mid and old_pin_mid != target:
            try:
                tg('unpinChatMessage', chat_id=TG_CHAT, message_id=old_pin_mid)
                print('Telegram: old pin unpinned', old_pin_mid)
            except SystemExit as e:
                print('Telegram: old pin was not unpinned:', e)
    for attempt in range(5):
        time.sleep(2)
        verified = tg('getChat', chat_id=TG_CHAT).get('pinned_message') or {}
        if same(verified):
            print('Telegram pinned message verified:', verified.get('message_id'))
            return
    raise SystemExit('Telegram pin verification failed: pinned message does not match the expected text/buttons')


def relink_tg(catalog, specs):
    """Replace reply markup of existing channel posts with current t.me named-app buttons.

    specs: iterable of (telegram_message_id, queue_post_index). The post index resolves
    the work exactly like publication, so the button payload matches the post content.
    """
    check_channels('tg')
    posts = load_posts()
    titles = load_map()
    for mid, idx in specs:
        if not (0 <= idx < len(posts)):
            raise SystemExit(f'relink: post index out of range: {idx}')
        wid = resolve(posts, titles, idx)
        work = catalog[wid]
        tg('editMessageReplyMarkup', chat_id=TG_CHAT, message_id=mid, reply_markup=tg_markup(work))
        print('TG relinked message', mid, '-> post', idx, 'work', wid)


def dry_run():
    """Offline validation used by reading-queues.yml: no tokens, no network."""
    catalog = load_catalog()
    titles = load_map()
    posts = load_posts()
    resolved = []
    for i in range(len(posts)):
        wid = resolve(posts, titles, i)
        assert wid in catalog, f'post {i}: unknown work {wid}'
        w = catalog[wid]
        url = work_url(w)
        assert url.startswith(BASE) and len(url) < 1000, (i, url)
        if w['available']:
            e = readable_edition(w)
            assert e and e['readable'] and (ROOT / 'docs/doyle' / e['textPath']).is_file(), (wid, e)
        tgm = tg_markup(w)
        assert tgm['inline_keyboard'][0][0]['url'] == tg_app_url(f"doyle_book_{wid}"), (i, tgm)
        assert tgm['inline_keyboard'][0][0]['url'].startswith('https://t.me/' + TG_BOT + '/doyle?startapp=doyle_book_')
        mb = max_buttons(w)
        assert mb and mb[0]['payload']['buttons'][0][0]['payload'] == f"doyle_book_{wid}"
        resolved.append(wid)
    for t, wid in titles.items():
        assert wid in catalog, (t, wid)
    w = pin_work(catalog)
    assert w['id'] in catalog and w['available']
    assert tg_app_url('doyle') == 'https://t.me/chehovreadingroombot/doyle?startapp=doyle'
    assert tg_app_url(f"doyle_book_10") == 'https://t.me/chehovreadingroombot/doyle?startapp=doyle_book_10'
    _, pin_payload, expected = max_pin_payload(catalog)
    assert button_payloads({'body': {'attachments': pin_payload['attachments']}}) == expected
    assert work_url(w).startswith(BASE + '?book=1')
    for day in range(181):
        for slot in (0, 1):
            assert 0 <= 2 * day + slot < 362
    avail = sorted({wid for wid in resolved if catalog[wid]['available']})
    pending = sorted({wid for wid in resolved if not catalog[wid]['available']})
    print(f'DRY RUN OK: 362 posts -> {len(set(resolved))} works; {len(avail)} readable now, {len(pending)} pending')
    print('readable mapped works:', ', '.join(map(str, avail)))
    print('pending mapped works:', ', '.join(map(str, pending)))


if __name__ == '__main__':
    event = env.get('EVENT', '')
    catalog = load_catalog()
    if event == 'schedule':
        if env.get('GITHUB_RUN_ATTEMPT', '1') != '1':
            sys.exit('Check delivery before retrying a post.')
        now = dt.datetime.now(moscow)
        posts = load_posts()
        i = scheduled_index(now, env.get('CRON'))
        if i is None:
            sys.exit(0)
        body = posts[i]
        wid = resolve(posts, load_map(), i)
        publish(env['PLATFORM'], body, catalog[wid])
    elif event == 'workflow_dispatch':
        platform = env.get('PLATFORM')
        requested = env.get('REQUESTED_PLATFORM', 'all') or 'all'
        if requested != 'all' and requested != platform:
            print(f'Skipping {platform} job: requested platform is {requested}')
            sys.exit(0)
        mode = env.get('MODE', 'check')
        if mode == 'check':
            check_state(platform, catalog)
        elif mode == 'setup':
            if platform == 'tg':
                setup_tg(catalog)
            elif platform == 'max':
                setup_max(catalog)
            else:
                raise SystemExit('Unknown PLATFORM: ' + str(platform))
        elif mode == 'cleanup-tg':
            # Delete specific channel messages (e.g. a duplicate pin candidate), ids in TG_DELETE_IDS.
            if platform != 'tg':
                print('cleanup-tg is a Telegram-only action; skipping on', platform)
                sys.exit(0)
            check_channels('tg')
            raw_ids = env.get('TG_DELETE_IDS', '')
            ids = [int(x) for x in re.findall(r'\d+', raw_ids)]
            assert ids, 'Set workflow input ids to comma-separated message ids'
            for mid in ids:
                try:
                    tg('deleteMessage', chat_id=TG_CHAT, message_id=mid)
                    print('TG deleted message', mid)
                except SystemExit as e:
                    print('TG delete failed for', mid, ':', e)
        elif mode == 'publish':
            # Emergency manual publication of a calendar post (queue index in TG_DELETE_IDS / input ids).
            posts = load_posts()
            i = publish_index(env.get('TG_DELETE_IDS'), len(posts))
            body = posts[i]
            wid = resolve(posts, load_map(), i)
            print(f'Manual publish: post {i} -> work {wid} on {platform}')
            publish(platform, body, catalog[wid])
        elif mode == 'relink-tg':
            # Update buttons on already-published TG posts after a link-format change.
            # ids format: "<tg message id>:<queue post index>,..." e.g. "7:0".
            if platform != 'tg':
                print('relink-tg is a Telegram-only action; skipping on', platform)
                sys.exit(0)
            specs = []
            for mid, idx in re.findall(r'(\d+)\s*:\s*(\d+)', env.get('TG_DELETE_IDS', '')):
                specs.append((int(mid), int(idx)))
            assert specs, 'Set workflow input ids as tgMessageId:queueIndex pairs, e.g. 7:0'
            relink_tg(catalog, specs)
        else:
            raise SystemExit('Unknown MODE: ' + str(mode))
    else:
        dry_run()
