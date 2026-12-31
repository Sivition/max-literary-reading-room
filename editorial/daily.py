import json
import os
import ssl
import sys
from pathlib import Path
from datetime import date, datetime, timedelta
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from zoneinfo import ZoneInfo

root = Path(__file__).resolve().parents[1]
max_tls = ssl.create_default_context(cafile=str(root / "editorial/max-api-ca.pem"))
catalog = {item["id"]: item for item in json.loads((root / "docs/data/catalog.json").read_text(encoding="utf-8"))}
queue = json.loads((root / "docs/data/daily-calendar.json").read_text(encoding="utf-8"))
moscow = ZoneInfo("Europe/Moscow")
bot = "se1000000160_bot"
chat = -82019031606621

def app_button(text, payload):
    return {"type":"open_app", "text":text, "web_app":bot, "payload":payload}

def keyboard(*buttons):
    return {"type":"inline_keyboard", "payload":{"buttons":[list(buttons)]}}

def post(entry, heading="Произведение дня"):
    book = catalog[entry["id"]]
    assert book["available"] and (root / "docs" / book["textPath"]).is_file()
    teaser = '«'+entry["teaser"]+'»' if entry["excerpt"] else entry["teaser"]
    return {"text":f"{heading}\n«{book['title']}» · ≈ {entry['minutes']} мин\n\n{teaser}",
            "attachments":[keyboard(app_button("Читать в MAX",f"book_{book['id']}"))],
            "disable_link_preview":True}

def api(method, path, body=None, **params):
    url = "https://platform-api2.max.ru" + path
    if params:
        url += "?" + urlencode(params)
    req = Request(url, method=method, data=json.dumps(body).encode("utf-8") if body else None,
                  headers={"Authorization":os.environ["MAX_BOT_TOKEN"], "Content-Type":"application/json"})
    try:
        with urlopen(req, timeout=20, context=max_tls) as response:
            return json.load(response)
    except HTTPError as exc:
        raise SystemExit(f"MAX {method} {path}: HTTP {exc.code}") from None
    except URLError:
        raise SystemExit(f"MAX {method} {path}: не удалось установить соединение") from None

def button_payloads(message):
    return {button.get("payload")
            for attachment in message.get("body",{}).get("attachments") or []
            if attachment["type"]=="inline_keyboard"
            for row in attachment["payload"]["buttons"]
            for button in row if button.get("type")=="open_app"}

def update_pin():
    path=f"/chats/{chat}/pin"
    message=api("GET",path).get("message") or {}
    body=message.get("body",{})
    required={"today","chekhov"}
    if button_payloads(message)==required:
        print("Две кнопки уже установлены.")
        return
    if button_payloads(message)!={"chekhov"} or not (body.get("text") or "").startswith("Чехов в деталях"):
        raise SystemExit("Текущий закреп не совпадает с навигационным постом. Изменений нет.")
    mid=body["mid"]
    updated=api("PUT","/messages",
        {"text":"Чехов в деталях\n\nНачните с рассказа дня или выберите произведение в каталоге.",
         "attachments":[keyboard(app_button("Рассказ дня","today"),app_button("Весь каталог","chekhov"))],
         "disable_link_preview":True},message_id=mid)
    if not updated.get("success"):
        raise SystemExit("MAX не подтвердил редактирование закрепа.")
    verified=api("GET",path).get("message") or {}
    if verified.get("body",{}).get("mid")!=mid or button_payloads(verified)!=required:
        raise SystemExit("MAX не подтвердил обе кнопки в закрепе.")
    print("Закреп обновлён:",mid)

sunday_notes = {
  "10": "Проследите, как меняется отношение семьи к доктору Топоркову. В какой сцене для вас особенно заметна цена этой перемены?",
  "14": "Ольга Михайловна должна улыбаться гостям. Где ей хотя бы ненадолго удаётся перестать играть роль хозяйки?",
  "18": "Доктор рассуждает о том, что страдание можно презреть. Какая деталь в палате лучше всего проверяет эту мысль?",
  "20": "Коврин счастлив, пока видит монаха. Если бы он был вашим другом, в какой момент вы бы вмешались?",
  "24": "Как меняется деревня, если посмотреть на неё сначала глазами Ольги, а потом глазами тех, кто прожил там всю жизнь?",
  "92": "Одна спичка ведёт сыщиков к стройной версии. На каком шаге вы бы попросили их остановиться и проверить самый первый вывод?",
  "135": "У летней компании свои обычаи и шутки. В какой момент становится ясно, что за общим весельем кто-то прячет тревогу?",
  "137": "Попробуйте рассказать о празднике так, как его описала бы газета. Какая подробность Чехова первой исчезла бы из заметки?",
  "146": "Кому из героев здесь позволено передумать, а кому приходится расплачиваться за чужую перемену настроения?",
  "408": "В какой момент вы поняли, что француз совершенно искренне беспокоится за соседа? А что подумал о нём сам сосед?",
  "439": "А вы бы сразу узнали почерк автора записки? Попробуйте перечитать начало, уже зная, кому выгодна эта прогулка.",
  "478": "Два человека отправляются за долгом. Что каждый из них собирается сделать по дороге туда и как объясняет своё поведение на обратном пути?",
  "495": "За одну ночь Лихарев успевает рассказать почти всю жизнь. Вы бы поверили такому попутчику или попросили его дочь рассказать свою версию?",
  "536": "Двое делят монастырскую келью. Один рассказывает о своих скитаниях, другой слушает. В какой момент вы перестали ждать, что у этой дороги найдётся конец?",
  "554": "Пока на станции решают, кто за что отвечает, в вагонах стоит живой скот. Что здесь сильнее действует на нервы — прямой отказ или вежливое обещание помочь?",
  "555": "Что раньше замечает Воротов — собственные успехи во французском или перемены в настроении Алисы Осиповны?",
  "558": "Рябовичу хватает одного мгновения в тёмной комнате, чтобы придумать целое будущее. В какой момент вы перестали разделять его надежду?",
  "565": "Первая встреча происходит за чаем, вторая — у поезда. Что общего в поведении людей, которые на минуту забыли, куда спешили?",
  "566": "Друзья Васильева умеют объяснить то, с чем он не может смириться. Какая из их попыток утешить его показалась вам самой беспомощной?",
  "575": "Ольга Ивановна безошибочно находит знаменитостей. В какой сцене вы впервые заметили талант Дымова?",
  "582": "По дороге к соседям Власич кажется Петру Михайлычу одним человеком, при встрече — другим. Какие слова он так и не решился произнести?",
  "587": "Когда именно дом, о котором мечтал Никитин, становится для него тесным? Что изменилось в доме за это время?",
  "592": "Шамохин долго говорит об Ариадне. Какой эпизод вы бы попросили её пересказать самой, прежде чем составить о ней мнение?",
  "600": "Старые друзья ждут от Подгорина помощи. Кто из них первым понял, что все представляют эту помощь по-разному?",
  "611": "Что мешает матери говорить с собственным сыном так же просто, как прежде? Вспомните, как с ним разговаривает Катя.",
  "612": "Что в решении Нади важнее — совет Саши или то, что она наконец услышала собственное желание?"
}

def publish_evening(payload, book_id=373):
    history = api("GET","/messages",chat_id=chat,count=30)["messages"]
    if any((msg.get("body",{}).get("text") or "")==payload["text"] for msg in history):
        print("Вечерний выпуск уже опубликован.")
        return
    result = api("POST","/messages",payload,chat_id=chat)["message"]
    if f"book_{book_id}" not in button_payloads(result):
        raise SystemExit("MAX отправил сообщение, но не подтвердил кнопку.")
    print("Опубликовано:",result["body"]["mid"])
    if result.get("url"):
        print("Ссылка:",result["url"])

if __name__ == "__main__":
    posts = {date.fromisoformat(entry["date"]): post(entry) for entry in queue}
    days=sorted(posts)
    assert len(posts)==len(queue)==len({row["id"] for row in queue})
    assert all(b-a==timedelta(days=1) for a,b in zip(days,days[1:]))
    evening = post({
        "id":373,"minutes":7,"excerpt":False,
        "teaser":"Землемер едет в темноте с молчаливым возницей. Чтобы не показать страха, он начинает хвастаться. Через несколько минут страшно уже обоим."
    },"Рассказ на вечер")
    if not os.environ.get("MAX_BOT_TOKEN"):
        if "--evening" in sys.argv:
            print(evening["text"])
        print(f"Проверено {len(posts)} тизеров. Публикация ожидает секрет MAX_BOT_TOKEN.")
        raise SystemExit(0)
    assert api("GET","/me")["username"] == bot
    channel = api("GET",f"/chats/{chat}")
    if channel.get("type") != "channel" or channel.get("chat_id") != chat:
        raise SystemExit("MAX: идентификатор или тип канала не совпадает; публикация отменена.")
    if "--evening" in sys.argv:
        publish_evening(evening)
        raise SystemExit(0)
    if "--update-pin" in sys.argv:
        update_pin()
        raise SystemExit(0)
    if "--check" in sys.argv:
        assert api("GET",f"/chats/{chat}/pin").get("message")
        print(f"MAX подтвердил бота, канал и закреп. В очереди {len(posts)} выпусков.")
        raise SystemExit(0)
    now = datetime.now(moscow)
    today = now.date()
    if "--sunday" in sys.argv:
        row=next((x for x in queue if x["date"]==today.isoformat()),None)
        if row and today.weekday()==6 and now.hour>=19 and row["id"] in sunday_notes:
            i=row["id"]
            payload=post(row)
            payload["text"]="Воскресное чтение · «"+catalog[i]["title"]+"»\n\n"+sunday_notes[i]
            publish_evening(payload,i)
        raise SystemExit(0)
    if today not in posts or now.hour<10:
        print("На текущее время нет выпуска.")
        raise SystemExit(0)
    history = api("GET","/messages",chat_id=chat,count=20)["messages"]
    for msg in history:
        if not (msg.get("body",{}).get("text") or "").startswith("Произведение дня\n"):
            continue
        if datetime.fromtimestamp(msg["timestamp"]/1000,moscow).date()==today:
            print("Сегодня уже есть публикация.")
            raise SystemExit(0)
    msg = api("POST","/messages",posts[today],chat_id=chat)["message"]
    print("Опубликовано:",msg["body"]["mid"])
