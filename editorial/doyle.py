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
    if env['EVENT']=='push':
        body='🔎 Читальня Артура Конан Дойла\n\nУтром на Бейкер-стрит нашли шляпу и гуся. К вечеру в дело вступил ювелир. Как одно связано с другим?\n\nПервое дело нашей читальни — «Голубой карбункул». Попробуйте угадать, что Холмс узнал о владельце шляпы ещё до встречи с ним.\n\nКроме расследований Холмса, здесь будут экспедиции профессора Челленджера, истории врачей и приключения бригадира Жерара.'
    else:
        day=(now.date()-dt.date(2027,1,1)).days
        if not 0<=day<181:sys.exit(0)
        slot=2*day+int(env['CRON'].startswith('0 16'))
        body=json.load(open('editorial/doyle-calendar.json',encoding='utf8'))[slot]
    publish(env['PLATFORM'],body)
