import json
import os
import ssl
import sys
from pathlib import Path
from datetime import datetime
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from zoneinfo import ZoneInfo

root = Path(__file__).resolve().parents[1]
max_tls = ssl.create_default_context(cafile=str(root / "editorial/max-api-ca.pem"))
catalog = {item["id"]: item for item in json.loads((root / "docs/data/catalog.json").read_text(encoding="utf-8"))}
queue = json.loads((root / "editorial/chekhov.json").read_text(encoding="utf-8"))
bot = "se1000000160_bot"
chat = -82019031606621

def button(book_id):
    return {"type":"inline_keyboard", "payload":{"buttons":[[
        {"type":"open_app", "text":"Читать в MAX", "web_app":bot, "payload":f"book_{book_id}"}
    ]]}}

def post(book_id, teaser):
    book = catalog[book_id]
    assert book["available"] and (root / "docs" / book["textPath"]).is_file()
    return {"text":f"Произведение дня\n«{book['title']}»\n\n{teaser}",
            "attachments":[button(book_id)], "disable_link_preview":True}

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

if __name__ == "__main__":
    posts = {book_id: post(book_id,teaser) for book_id,teaser in queue}
    if len(posts)!=len(queue):
        raise SystemExit("Повтор в редакционной очереди")
    if not os.environ.get("MAX_BOT_TOKEN"):
        print(f"Проверено {len(posts)} тизеров. Публикация ожидает секрет MAX_BOT_TOKEN.")
        raise SystemExit(0)
    assert api("GET","/me")["username"] == bot
    channel = api("GET",f"/chats/{chat}")
    assert channel["type"]=="channel" and channel["title"]=="Чехов в деталях | Читальня"
    if "--check" in sys.argv:
        assert api("GET",f"/chats/{chat}/pin").get("message")
        print(f"MAX подтвердил бота, канал и закреп. В очереди {len(posts)} выпусков.")
        raise SystemExit(0)
    today = datetime.now(ZoneInfo("Europe/Moscow")).date()
    history = api("GET","/messages",chat_id=chat,count=100)["messages"]
    sent = set()
    for msg in history:
        if not (msg.get("body",{}).get("text") or "").startswith("Произведение дня\n"):
            continue
        if datetime.fromtimestamp(msg["timestamp"]/1000,ZoneInfo("Europe/Moscow")).date()==today:
            print("Сегодня уже есть публикация.")
            raise SystemExit(0)
        for attachment in msg["body"].get("attachments") or []:
            if attachment["type"]=="inline_keyboard":
                for row in attachment["payload"]["buttons"]:
                    sent.update(b.get("payload") for b in row if b.get("type")=="open_app")
    for book_id,payload in posts.items():
        if f"book_{book_id}" not in sent:
            msg = api("POST","/messages",payload,chat_id=chat)["message"]
            print("Опубликовано:",msg["body"]["mid"])
            break
    else:
        print("Редакционная очередь завершена.")
