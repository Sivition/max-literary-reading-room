"""Doyle reading-room posts: daily questions (10:00 / 19:00 MSK) with links/buttons to the catalogue.

Modes:
  schedule (cron)      publish the calendar post for the current Moscow slot;
  workflow_dispatch / any other event   setup: update the pinned messages in Telegram and MAX (no duplicates).
"""
import os,json,re,sys,datetime as dt,urllib.request as u
from pathlib import Path
from daily import api,moscow,app_button,keyboard,button_payloads
env=os.environ
ROOT=Path(__file__).resolve().parents[1]
BASE='https://sivition.github.io/max-literary-reading-room/doyle/'
TG_CHAT=-1005772785233
MAX_CHAT=-83052718548317
CHANNEL_TITLE='Книги Артура Конан Дойла'
TG_BOT='chehovreadingroombot'
MAX_BOT='se1000000160_bot'

def tg(method,**data):
    req=u.Request('https://api.telegram.org/bot'+env['TG_TOKEN']+'/'+method,json.dumps(data).encode(),{'Content-Type':'application/json'})
    try:
        with u.urlopen(req,timeout=25) as f:
            res=json.load(f)
        if not res.get('ok'):
            raise SystemExit('Telegram '+method+' '+str(res.get('description','error'))[:120])
        return res['result']
    except SystemExit:
        raise
    except Exception as e:
        raise SystemExit('Telegram '+method+' '+str(getattr(e,'code','network failure'))) from None

def load_catalog():
    data=json.loads((ROOT/'docs/doyle/data/catalog.json').read_text(encoding='utf8'))
    return {w['id']:w for w in data['works']}

def load_map():
    return json.loads((ROOT/'editorial/doyle-map.json').read_text(encoding='utf8'))['titles']

def load_posts():
    posts=json.loads((ROOT/'editorial/doyle-calendar.json').read_text(encoding='utf8'))
    assert len(posts)==len(set(posts))==362
    assert all(0<len(p)<4096 for p in posts)
    return posts

def resolve(posts,titles,i):
    """Catalogue work id for post i: quoted title, or the next titled post for riddle posts."""
    j=i
    while j<len(posts):
        m=re.match(r'[^\n]*?«([^»]+)»',posts[j])
        if m:
            t=m.group(1)
            if t not in titles: raise SystemExit(f'Post {j}: title {t!r} is not mapped in doyle-map.json')
            return titles[t]
        j+=1
    raise SystemExit(f'Post {i}: cannot resolve a work')

def readable_edition(work):
    return next((e for e in work['editions'] if e.get('readable') and e.get('textPath')),None)

def work_url(work):
    url=f"{BASE}?book={work['id']}"
    e=readable_edition(work)
    if e: url+='&edition='+str(e['id'])
    return url

def tg_markup(work):
    return {'inline_keyboard':[[{'text':'Читать' if work['available'] else 'В каталоге','url':work_url(work)}]]}

def max_buttons(work):
    return [keyboard(app_button('Читать в MAX' if work['available'] else 'В каталоге',f"doyle_book_{work['id']}"))]

def check_channels(platform):
    # Hard checks are IDs/type/bot identity; the display title is only reported
    # because the exact channel name can be edited by the owner at any time.
    if platform=='tg':
        info=tg('getChat',chat_id=TG_CHAT)
        assert info['id']==TG_CHAT and info['type']=='channel', info
        me=tg('getMe')
        assert me['username'].lower()==TG_BOT, me.get('username')
        if info.get('title')!=CHANNEL_TITLE:
            print('Telegram channel title differs from expected:',repr(info.get('title')),'expected',repr(CHANNEL_TITLE))
        return info
    info=api('GET',f'/chats/{MAX_CHAT}')
    assert info['chat_id']==MAX_CHAT and info['type']=='channel', info
    me=api('GET','/me')
    assert me['username']==MAX_BOT, me.get('username')
    if info.get('title')!=CHANNEL_TITLE:
        print('MAX channel title differs from expected:',repr(info.get('title')),'expected',repr(CHANNEL_TITLE))
    return info

def publish(platform,body,work):
    check_channels(platform)
    if platform=='tg':
        res=tg('sendMessage',chat_id=TG_CHAT,text=body,protect_content=True,reply_markup=tg_markup(work))
        assert res.get('message_id')
        print('Telegram sent',res['message_id'],'work',work['id'])
    else:
        if any(m.get('body',{}).get('text')==body for m in api('GET','/messages',chat_id=MAX_CHAT,count=20)['messages']):
            print('MAX: already sent')
            return
        payload={'text':body,'attachments':max_buttons(work),'disable_link_preview':True}
        res=api('POST','/messages',payload,chat_id=MAX_CHAT)['message']
        payloads=button_payloads(res)
        if f"doyle_book_{work['id']}" not in payloads:
            raise SystemExit(f"MAX message {res.get('body',{}).get('mid')} has unexpected buttons: {sorted(payloads)}")
        print('MAX sent',res['body']['mid'],'work',work['id'])

PIN_TEXT=("Читальня Артура Конан Дойла\n\n"
 "Шерлок Холмс, профессор Челленджер, бригадир Жерар, исторические романы, рассказы и публицистика — в одном приложении.\n\n"
 "Уже открыты для чтения 73 издания из Викитеки. В читальне есть поиск, избранное, история, оглавление, выбор перевода, размер шрифта, три темы и продолжение с последнего места.\n\n"
 "Каждый день в 10:00 — рассказ или глава, в 19:00 — подсказка и вопрос к тексту.")

def pin_work(catalog):
    w=catalog.get(1) or next(w for w in catalog.values() if w['available'])
    return w

def setup_max(catalog):
    check_channels('max')
    w=pin_work(catalog)
    payload={'text':PIN_TEXT,'attachments':[keyboard(app_button('Открыть читальню','doyle'),app_button(f"Читать «{w['title']}»",f"doyle_book_{w['id']}"))],'disable_link_preview':True}
    expected={'doyle',f"doyle_book_{w['id']}"}
    path=f'/chats/{MAX_CHAT}/pin'
    pinned=(api('GET',path).get('message') or {})
    mid=pinned.get('body',{}).get('mid')
    if mid and pinned.get('body',{}).get('text')==PIN_TEXT and button_payloads(pinned)==expected:
        print('MAX pinned message is up to date:',mid)
        return
    if mid:
        try:
            api('PUT','/messages',payload,message_id=mid)
        except SystemExit as e:
            print('MAX: cannot edit pinned message, posting a new pin:',e)
            mid=None
    if not mid:
        sent=api('POST','/messages',payload,chat_id=MAX_CHAT)['message']
        mid=sent['body']['mid']
        api('PUT',path,{'message_id':mid})
    verified=api('GET',path).get('message') or {}
    if verified.get('body',{}).get('mid')!=mid or verified.get('body',{}).get('text')!=PIN_TEXT or button_payloads(verified)!=expected:
        raise SystemExit('MAX pin verification failed')
    print('MAX pinned message updated:',mid)

def setup_tg(catalog):
    info=check_channels('tg')
    w=pin_work(catalog)
    url=work_url(w)
    markup={'inline_keyboard':[[{'text':'Открыть читальню','url':BASE},{'text':f"Читать «{w['title']}»",'url':url}]]}
    def same(m):
        if not m or m.get('text')!=PIN_TEXT: return False
        rows=(m.get('reply_markup') or {}).get('inline_keyboard') or []
        urls=[b.get('url') for row in rows for b in row]
        return urls==[BASE,url]
    pin=info.get('pinned_message')
    target=None
    if same(pin):
        print('Telegram pinned message is up to date:',pin.get('message_id'))
        return
    if pin and not pin.get('pinned_message'):
        mid=pin.get('message_id')
        try:
            if pin.get('text')==PIN_TEXT:
                tg('editMessageReplyMarkup',chat_id=TG_CHAT,message_id=mid,reply_markup=markup)
            else:
                tg('editMessageText',chat_id=TG_CHAT,message_id=mid,text=PIN_TEXT,reply_markup=markup,disable_web_page_preview=True)
            target=mid
        except SystemExit as e:
            if 'not modified' not in str(e):
                print('Telegram: cannot edit pinned message, posting a new pin:',e)
                target=None
    old_unpin=pin.get('message_id') if pin and not target else None
    if target is None:
        sent=tg('sendMessage',chat_id=TG_CHAT,text=PIN_TEXT,reply_markup=markup,protect_content=True,disable_web_page_preview=True)
        target=sent['message_id']
        tg('pinChatMessage',chat_id=TG_CHAT,message_id=target,disable_notification=True)
        if old_unpin and old_unpin!=target:
            try: tg('unpinChatMessage',chat_id=TG_CHAT,message_id=old_unpin)
            except SystemExit as e: print('Telegram: old pin was not unpinned:',e)
    verified=tg('getChat',chat_id=TG_CHAT).get('pinned_message') or {}
    if not same(verified):
        raise SystemExit('Telegram pin verification failed: pinned message does not match the expected text/buttons')
    print('Telegram pinned message updated:',verified.get('message_id'))

def dry_run():
    """Offline validation used by reading-queues.yml: no tokens, no network."""
    catalog=load_catalog(); titles=load_map(); posts=load_posts()
    assert len(posts)==362
    resolved=[]
    for i,p in enumerate(posts):
        wid=resolve(posts,titles,i)
        assert wid in catalog, f'post {i}: unknown work {wid}'
        w=catalog[wid]
        url=work_url(w)
        assert url.startswith(BASE) and len(url)<1000, (i,url)
        if w['available']:
            e=readable_edition(w)
            assert e and e['readable'] and (ROOT/'docs/doyle'/e['textPath']).is_file(), (wid,e)
        # platform payloads must build for every post
        tg=tg_markup(w); assert tg['inline_keyboard'][0][0]['url']==url
        mb=max_buttons(w); assert mb and mb[0]['payload']['buttons'][0][0]['payload']==f"doyle_book_{wid}"
        resolved.append(wid)
    # every calendar title is mapped and every mapped id exists
    for t,wid in titles.items():
        assert wid in catalog, (t,wid)
    # pin payloads
    w=pin_work(catalog)
    assert w['id'] in catalog and w['available']
    max_pin={'text':PIN_TEXT,'attachments':[keyboard(app_button('Открыть читальню','doyle'),app_button(f"Читать «{w['title']}»",f"doyle_book_{w['id']}"))]}
    assert button_payloads({'body':{'attachments':max_pin['attachments']}})=={'doyle',f"doyle_book_{w['id']}"}
    tg_url=work_url(w)
    assert tg_url.startswith(BASE+'?book=1')
    # schedule indexing across the whole campaign
    for day in range(181):
        for slot in (0,1):
            i=2*day+slot
            assert 0<=i<362
    avail=sorted({wid for wid in resolved if catalog[wid]['available']})
    pending=sorted({wid for wid in resolved if not catalog[wid]['available']})
    print(f'DRY RUN OK: 362 posts -> {len(set(resolved))} works; {len(avail)} readable now, {len(pending)} pending')
    print('readable mapped works:', ', '.join(map(str,avail)))
    print('pending mapped works:', ', '.join(map(str,pending)))

if __name__=='__main__':
    now=dt.datetime.now(moscow)
    catalog=load_catalog()
    if env.get('DRY_RUN')=='1':
        dry_run(); sys.exit(0)
    if env.get('EVENT')!='schedule':
        platform=env.get('PLATFORM')
        if platform=='tg': setup_tg(catalog)
        elif platform=='max': setup_max(catalog)
        else: raise SystemExit('Unknown PLATFORM: '+str(platform))
        sys.exit(0)
    if env.get('GITHUB_RUN_ATTEMPT','1')!='1':
        sys.exit('Check delivery before retrying a post.')
    posts=load_posts()
    day=(now.date()-dt.date(2027,1,1)).days
    slots={'0 7 * * *':0,'0 16 * * *':1}
    if env.get('CRON') not in slots:
        sys.exit('Unknown schedule: '+str(env.get('CRON')))
    slot=slots[env['CRON']]
    if not 0<=day<181 or not (10+9*slot<=now.hour<(19 if not slot else 24)):
        sys.exit(0)
    i=2*day+slot
    body=posts[i]
    wid=resolve(posts,load_map(),i)
    work=catalog[wid]
    publish(env['PLATFORM'],body,work)
