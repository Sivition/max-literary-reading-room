"""Preview by default. Production requires a pinned launch date and explicit flag."""
import os, json, sys
from pathlib import Path
from datetime import datetime, date, timezone, timedelta
channel=-82082529699165
books={b['id']:b for b in json.loads((Path(__file__).resolve().parents[1]/'docs/wells/data/catalog.json').read_text(encoding='utf8'))}
first={1:'Что останется от человечества через восемьсот тысяч лет?',68:'За дверью обычной лавки отец и сын находят настоящую магию. Но видят они совсем разное.',6:'Марсиане высаживаются в английской провинции. Как долго продержится привычный мир?',60:'В долине, где никто не видит, зрение оказывается странной способностью. Кому здесь придётся учиться жить заново?',5:'Стать невидимым удалось. Как теперь поесть, согреться и пройти по снегу?',3:'После кораблекрушения Прендик попадает на остров. Что скрывается за дверью лаборатории?',9:'Два путешественника летят на Луну. У одного научный интерес, у другого деловая хватка.'}
order=list(first)+[i for i in books if i not in first]
def card(i):
    if i is None:
        return 'Книги Герберта Уэллса\n\nНачните с «Машины времени» или выберите книгу в каталоге. В читальне можно менять размер шрифта и возвращаться к месту чтения.', 'Каталог', 'wells'
    b=books[i]
    genre={'novels':'Роман','stories':'Рассказ','nonfiction':'Публицистика','plays':'Пьеса','collections':'Сборник'}[b['category']]
    note=' · '.join(str(v) for v in [genre,b.get('original'),b.get('year')] if v)
    return (f"Книга дня · Герберт Уэллс\n«{b['title']}»\n\n"+first.get(i,note),'Читать',f'wells_book_{i}')
if __name__=='__main__':
    assert len(set(order))==len(order)==113
    if sys.argv[1:]!=['--publish']:
        for i in [None]+order: print(card(i))
        sys.exit()
    from daily import api,keyboard,app_button,bot,moscow
    now=datetime.now(moscow)
    n=(now.date()-date.fromisoformat(os.environ['WELLS_START'])).days
    if n<0 or n>=len(order) or now.hour<10: sys.exit()
    info=api('GET',f'/chats/{channel}')
    if info.get('chat_id')!=channel or info.get('type')!='channel' or api('GET','/me')['username']!=bot:
        sys.exit('Wrong destination')
    history=api('GET','/messages',chat_id=channel,count=100)['messages']
    def send(i):
        text,label,key=card(i)
        for msg in history:
            if msg.get('body',{}).get('text')==text: return msg
        return api('POST','/messages',{'text':text,'attachments':[keyboard(app_button(label,key))]},chat_id=channel)['message']
    if n==0:
        send(None)
    send(order[n])
