"""Preview by default. Production requires a pinned launch date and explicit flag."""
import os, json, sys
from pathlib import Path
from datetime import datetime, date, timezone, timedelta
channel=-82082529699165
books={b['id']:b for b in json.loads((Path(__file__).resolve().parents[1]/'docs/wells/data/catalog.json').read_text(encoding='utf8'))}
first={1:'Что останется от человечества через восемьсот тысяч лет?',68:'За дверью обычной лавки отец и сын находят настоящую магию. Но видят они совсем разное.',6:'Марсиане высаживаются в английской провинции. Как долго продержится привычный мир?',60:'В долине, где никто не видит, зрение оказывается странной способностью. Кому здесь придётся учиться жить заново?',5:'Стать невидимым удалось. Как теперь поесть, согреться и пройти по снегу?',3:'После кораблекрушения Прендик попадает на остров. Что скрывается за дверью лаборатории?',9:'Два путешественника летят на Луну. У одного научный интерес, у другого деловая хватка.'}

import re,random,xml.etree.ElementTree as ET
from functools import lru_cache
data=Path(__file__).resolve().parents[1]/'docs/wells'
ed=json.loads((data/'data/editions/index.json').read_text(encoding='utf8'))
genres=dict(stories='Рассказ',novels='Роман',nonfiction='Публицистика',plays='Пьеса',collections='Сборник')
pin='Герберт Уэллс • Электронная библиотека\n\nЗдесь собраны романы, повести, рассказы и публицистика Герберта Уэллса. В каталоге 113 произведений. Выбирайте издание, меняйте размер шрифта и сохраняйте книги в избранное.\n\nС чего начать? Например, с «Машины времени». А если есть только один свободный вечер, загляните в «Волшебную лавку».\n\nВ 10:00 — чтение дня, в 19:00 — отрывок или вопрос к книге. Время московское.'
rng=random.Random(310126)
rest=[i for i in books if i not in first]
rng.shuffle(rest)
order=list(first)+rest
again=[i for i in order if books[i]['category'] in ('stories','novels') and i not in (45,58,62)][:69]
order+=again
questions=[
'В новогоднюю ночь мы обычно заглядываем на год вперёд. А если можно выбрать любую дату, но только одну?\\n\\nВ прошлое, чтобы увидеть знакомый дом задолго до своего рождения? Или в будущее, чтобы узнать, что останется от него через сто лет?\\n\\nКакой рычаг вы бы потянули?',
'Отец пытается понять, как устроен фокус. Сын просто радуется чуду. Чьими глазами вы смотрели на лавку?',
'Марсиане оказываются на Земле, и привычный порядок рушится. Какая мелочь из обычной жизни первым делом выдала бы вам, что мир изменился?',
'В долине никто не понимает, что такое зрение. Какими словами вы объяснили бы там цвет неба?',
'Гриффин может исчезнуть из виду, но снег всё равно выдаёт его шаги. Что ещё могло бы выдать невидимку в современном городе?',
'Кто на острове страшнее — обитатели, которых встречает Прендик, или человек, который их создал?',
'Один видит на Луне научное открытие, другой — возможность разбогатеть. Кого из них вы взяли бы в экспедицию?']
@lru_cache(None)
def lines(i):
    for t in books[i]['telegramFiles']:
        item=ed[t['url'].split('/')[-1]]
        if 'belorusskom' in t['title'] or item['format']!='fb2': continue
        tree=ET.parse(data/item['file'])
        result=[]
        for p in tree.findall('.//{*}body/{*}section//{*}p'):
            s=' '.join(''.join(p.itertext()).split())
            if 85<=len(s)<=340 and s[-1] in '.!?…»' and not re.search(r'https?|www\.|перевод|издатель|©|ISBN|предислов|редакци|составител|\[|\]|примечан|библиотек|электронн|OCR|содержание',s,re.I) and not re.search(r'\d{4}\s*[-–—]',s):
                result.append(s)
            if len(result)>=24: break
        return list(dict.fromkeys(result))
    return []
discussion={
  "32": "Вам предлагают безупречный алмаз за смешную цену. Что вы проверите первым — камень или историю продавца?",
  "33": "Вы можете остановить вращение Земли одним словом. Что ещё придётся приказать в ту же секунду?",
  "35": "Зелёная дверь снова появилась на улице. Вы опаздываете на самую важную встречу в жизни. Откроете?",
  "38": "Если в хрустальном яйце можно увидеть другой мир, кто в эту минуту смотрит оттуда на нас?",
  "42": "Незнакомый старик предлагает сделать вас наследником. Какой пункт в завещании заставил бы вас отказаться?",
  "49": "Привидение забыло, как исчезать. С чего вы начнёте разговор, если оно само боится до смерти?",
  "50": "Пока для остальных проходит секунда, вы успеваете прогуляться по городу. Почему лучше идти медленно?",
  "52": "Вы на острове с единственным в мире птенцом вымершей птицы. Как изменится ваша жизнь, когда он вырастет?",
  "53": "Что сильнее подгоняет беглеца — содержимое пробирки или его представление о том, что там внутри?",
  "55": "Пайкрафт просил избавить его от веса. Как точнее сформулировать просьбу, чтобы потом не пришлось ходить по потолку?",
  "56": "Вы заметили ошибку в собственной экзаменационной работе, пока никто не смотрит. Исправите?",
  "61": "После этого рассказа даже на самый обычный подоконник смотришь с подозрением. Вы бы оставили у себя такую орхидею?",
  "64": "Как выглядела бы карта Южной Америки, если бы границы на ней проводили муравьи?",
  "65": "На глубине за стеклом появляется свет. Каким знаком вы бы ответили, чтобы вас поняли?",
  "69": "Можно сразу обрести знание, съев одно яблоко. Что остановило бы вас перед первым укусом?",
  "70": "Дэвидсон стоит в одной комнате, а видит совсем другое место. Как убедиться, что перед ним реальный пейзаж?"
}
discussion={int(k):v for k,v in discussion.items()}
def card(n,evening):
    i=order[n]
    b=books[i]
    title='«'+b['title']+'»'
    kind=genres[b['category']]
    q=lines(i)
    if evening and n<7:
        body='Вопрос к книге · '+title+'\n\n'+questions[n].replace('\\n','\n')
    elif evening and n<113 and i in discussion:
        body='Вечерний эксперимент · '+title+'\n\n'+discussion[i]
    elif evening and i==106:
        body='Вопрос к книге · '+title+'\n\nЕсли бы историю нашего века пришлось рассказать через один бытовой предмет, что бы вы выбрали?'
    elif not evening and n<7:
        body='Книга дня · Герберт Уэллс\n'+title+'\n\n'+first[i]
    elif not evening and n<113:
        meta=' · '.join(str(v) for v in [kind,b.get('original'),b.get('year')] if v)
        body='Чтение дня · '+title+'\n'+meta
        if len(q)>3: body+='\n\n«'+q[0]+'»'
    else:
        pos=(1 if len(q)>3 else 0) if n<113 else 2+int(evening)
        if pos<len(q):
            body=('Вечер с Уэллсом' if evening else 'Возвращаемся к книге')+' · '+title+'\n\n«'+q[pos]+'»'
        else:
            body=('Вечерняя пара' if evening else 'Книги рядом')+'\n\n'+title+' и «'+books[order[(n+17+int(evening))%113]]['title']+'». Что прочитали бы первым?'
    return body,i
if __name__=='__main__':
    assert len(order)==182 and len(set(order))==113
    if sys.argv[1:]!=['--publish']:
        posts=[card(n,e)[0] for n in range(182) for e in [False,True]]
        print(len(posts),len(set(posts)),max(map(len,posts)))
        print([i for i in set(order) if len(lines(i))<4])
        assert len(set(posts))==364
        sys.exit()
    from daily import api,keyboard,app_button,bot,moscow
    now=datetime.now(moscow)
    n=(now.date()-date.fromisoformat(os.environ['WELLS_START'])).days
    if n<0 or n>=len(order): sys.exit()
    info=api('GET',f'/chats/{channel}')
    if info.get('chat_id')!=channel or info.get('type')!='channel' or api('GET','/me')['username']!=bot:
        sys.exit('Wrong destination')
    history=api('GET','/messages',chat_id=channel,count=100)['messages']
    def payload(text,label,key):
        return {'text':text,'attachments':[keyboard(app_button(label,key))],'disable_link_preview':True}
    if os.getenv('WELLS_SETUP')=='yes':
        old=next((m for m in history if m['body'].get('text','').startswith('Книги Герберта Уэллса\n\nНачните')),None)
        if old:
            api('PUT','/messages',payload(pin,'Каталог','wells'),message_id=old['body']['mid'])
        for text,i in [
            ('Три двери в мир Уэллса\n\n«Волшебная лавка» — поход за подарком, который отец и сын запомнят совершенно по-разному.\n\n«Дверь в стене» — выбор между важной встречей и садом, куда мечтал вернуться с детства.\n\n«Новейший ускоритель» — прогулка по улице, на которой почти остановилось время.\n\nКакую дверь откроете первой?',68),
            ('Что будем читать в январе?\n\n❤️ Короткие рассказы на один вечер\n🔥 Романы о путешествиях и открытиях\n👍 И то и другое\n\nОставьте реакцию под этим постом. А пока попробуйте «Новейший ускоритель». Сколько дел вы бы успели сделать, пока за окном падает одна капля дождя?',50)]:
            if not any(m['body'].get('text')==text for m in history):
                api('POST','/messages',payload(text,'Волшебная лавка' if i==68 else 'Новейший ускоритель',f'wells_book_{i}'),chat_id=channel)
        sys.exit()
    if now.hour<10: sys.exit()
    text,i=card(n,now.hour>=19)
    if not any(m['body'].get('text')==text for m in history):
        api('POST','/messages',payload(text,'Читать',f'wells_book_{i}'),chat_id=channel)
