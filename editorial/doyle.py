import os,json,sys,datetime as dt,urllib.request as u
from daily import api,moscow
env=os.environ
def tg(method,**data):
    req=u.Request('https://api.telegram.org/bot'+env['TG_TOKEN']+'/'+method,json.dumps(data).encode(),{'Content-Type':'application/json'})
    try:
        with u.urlopen(req,timeout=25) as f:return json.load(f)['result']
    except Exception as e:raise SystemExit('Telegram '+method+' '+str(getattr(e,'code','network failure'))) from None

def publish(platform,body):
    title='Книги Артура Конан Дойла'
    if platform=='tg':
        cid=-1005772785233
        info=tg('getChat',chat_id=cid)
        assert info['title']==title and info['type']=='channel'
        assert tg('getMe')['username'].lower()=='chehovreadingroombot'
        print('Telegram sent',tg('sendMessage',chat_id=cid,text=body,protect_content=True)['message_id'])
    else:
        cid=-83052718548317
        info=api('GET',f'/chats/{cid}')
        assert info['title']==title and info['type']=='channel' and info['chat_id']==cid
        assert api('GET','/me')['username']=='se1000000160_bot'
        if any(m['body'].get('text')==body for m in api('GET','/messages',chat_id=cid,count=20)['messages']):return
        print('MAX sent',api('POST','/messages',{'text':body},chat_id=cid)['message']['body']['mid'])

if __name__=='__main__':
    now=dt.datetime.now(moscow)
    if env['EVENT']!='schedule':
        print('Launch post already sent. No automatic resend on configuration changes.')
        sys.exit(0)
    if env.get('GITHUB_RUN_ATTEMPT','1')!='1':
        sys.exit('Check delivery before retrying a post.')
    day=(now.date()-dt.date(2027,1,1)).days
    slots={'0 7 * * *':0,'0 16 * * *':1}
    slot=slots[env['CRON']]
    if not 0<=day<181 or not (10+9*slot<=now.hour<(19 if not slot else 24)):
        sys.exit(0)
    posts=json.load(open('editorial/doyle-calendar.json',encoding='utf8'))
    assert len(posts)==len(set(posts))==362
    body=posts[2*day+slot]
    catalog_url='https://sivition.github.io/max-literary-reading-room/doyle/index.html?v=1'
    if (slot==0 and day<61) or (slot==1 and 61<=day<122) or (slot==0 and day>=122):
        titles=['Скандал в Богемии','Союз рыжих','Голубой карбункул','Пёстрая лента','Знатный холостяк','Берилловая диадема','Медные буки','Серебряный','Жёлтое лицо','Обряд дома Месгрейвов','Горбун','Грек-переводчик','Морской договор','Последнее дело Холмса','Собака Баскервилей','Пустой дом','Подрядчик из Норвуда','Одинокая велосипедистка','Чёрный Питер','Шесть Наполеонов','Три студента','Пропавший регбист','Вампир в Суссексе','Загадка Торского моста','Затерянный мир','Этюд в багровых тонах','Отравленный пояс']
        ids=[0,1,2,3,5,6,8,9,10,11,12,13,16,17,19,20,21,22,24,26,28,29,34,35,51,54,60]
        key=next((i for t,i in zip(titles,ids) if '«'+t+'»' in body),None)
        if key is not None:
            body+='\n\nЧитать → '+catalog_url+'#b'+str(key)
        elif day%7==0:
            body+='\n\nДругие произведения в каталоге → '+catalog_url
    publish(env['PLATFORM'],body)
