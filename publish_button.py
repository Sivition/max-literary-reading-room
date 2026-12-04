"""Publish to an empty channel or pin an existing matching post. Python 3 + requests."""
import argparse
import getpass
import os
import re
import requests

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--chat", type=int, required=True)
p.add_argument("--channel-title", required=True)
p.add_argument("--author", required=True, help="Registered author key in library.js")
p.add_argument("--author-name", required=True)
p.add_argument("--bot", required=True, help="Actual username, without @")
p.add_argument("--mid", help="Existing post with the correct button")
p.add_argument("--replace-link-post", action="store_true", help="Replace the navigation pin if it contains the exact Mini App link")
p.add_argument("--publish", action="store_true", help="Default is read-only")
args = p.parse_args()
if not re.fullmatch(r"[a-z0-9_-]{1,64}",args.author) or not re.fullmatch(r"[A-Za-z0-9_]+",args.bot):
    p.error("Проверьте параметры автора и имя бота.")
link = f"https://max.ru/{args.bot}?startapp={args.author}"
session = requests.Session()
session.headers["Authorization"] = os.environ.get("MAX_BOT_TOKEN") or getpass.getpass("Токен MAX: ")

def api(method, path, **kwargs):
    r = session.request(method,"https://platform-api2.max.ru"+path,allow_redirects=False,timeout=20,**kwargs)
    if r.status_code != 200: raise SystemExit(f"MAX вернул HTTP {r.status_code} для {method} {path}.")
    return r.json()

def check_button(message):
    for a in message.get("body",{}).get("attachments") or []:
        if a["type"] == "inline_keyboard":
            for row in a["payload"]["buttons"]:
                if any(b.get("type")=="open_app" and b.get("text") in ("Читать","Читать в MAX")
                       and b.get("payload")==args.author
                       and (b.get("web_app") in (args.bot, "https://max.ru/"+args.bot)
                            or b.get("contact_id")==bot["user_id"]) for b in row):
                    return True
    return False

bot = api("GET","/me")
if bot.get("username") != args.bot:
    raise SystemExit("Токен другого бота.")
chat_path = f"/chats/{args.chat}"
chat = api("GET",chat_path)
if chat.get("type")!="channel" or chat.get("title")!=args.channel_title:
    raise SystemExit("Название или тип канала расходится с настройкой.")
pin = chat.get("pinned_message")
if pin and check_button(pin):
    print("Кнопка уже закреплена:",pin["body"]["mid"])
    raise SystemExit(0)
def is_link_post(message):
    body = message.get("body", {})
    return link in (body.get("text") or "") and not check_button(message)

if pin and not (args.replace_link_post and is_link_post(pin)):
    raise SystemExit("В канале уже есть другой закреп.")
history = api("GET","/messages",params={"chat_id":args.chat,"count":100})["messages"]
if args.mid:
    matches = api("GET","/messages",params={"message_ids":args.mid})["messages"]
    if len(matches)!=1 or matches[0].get("recipient",{}).get("chat_id")!=args.chat or not check_button(matches[0]):
        raise SystemExit("Существующий пост и кнопка не подтверждены.")
    mid = args.mid
else:
    matches = [m for m in history if check_button(m)]
    if history and len(matches)!=1 and not (
        args.replace_link_post and len(history)==1 and is_link_post(history[0])
    ):
        raise SystemExit("В истории есть посты. Проверьте прежний пост до публикации.")
    mid = matches[0]["body"]["mid"] if matches else None
print("Канал:",args.channel_title,"Кнопка: Читать, Mini App:",link)
if not args.publish: raise SystemExit(0)
if not mid:
    payload = {"text":"Чехов в деталях\n\nРассказы, пьесы и письма Антона Чехова. Выберите произведение, чтобы открыть полный текст.",
        "disable_link_preview":True,
        "attachments":[{"type":"inline_keyboard","payload":{"buttons":[[
            {"type":"open_app","text":"Читать в MAX","web_app":args.bot,"payload":args.author}]]}}]}
    sent = api("POST","/messages",params={"chat_id":args.chat},json=payload)["message"]
    mid = sent["body"]["mid"]
    print("Пост:",mid)
    if not check_button(sent): raise SystemExit("Требуется проверка кнопки в созданном посте.")
result = api("PUT",chat_path+"/pin",json={"message_id":mid,"notify":False})
if not result.get("success"): raise SystemExit("MAX отказал в закреплении.")
verified = api("GET",chat_path+"/pin").get("message") or {}
if verified.get("body",{}).get("mid")!=mid or not check_button(verified):
    raise SystemExit("Проверка закрепа требует просмотра в MAX.")
print("Закреп и ссылка проверены:",mid)
