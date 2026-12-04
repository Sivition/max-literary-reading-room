"""Restricted public-channel control. No credentials or private data in output."""
import hashlib
import json
import os
import re
from pathlib import Path
from daily import api, bot, chat, catalog, app_button, keyboard

def require(condition, message):
    if not condition:
        raise SystemExit(message)

def emit(value):
    print("MAX_RESULT " + json.dumps(value, ensure_ascii=False))

def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def summary(message):
    body = message.get("body", {})
    text = body.get("text") or ""
    buttons = []
    for a in body.get("attachments") or []:
        if a.get("type") == "inline_keyboard":
            for row in a.get("payload", {}).get("buttons", []):
                for b in row:
                    if b.get("type") == "open_app":
                        buttons.append({"text": b.get("text"), "payload": b.get("payload")})
    return {"mid": body.get("mid"), "text": text, "text_sha256": digest(text),
            "buttons": buttons, "url": message.get("url")}

def payload(command):
    text = command.get("text")
    require(isinstance(text, str) and 0 < len(text.strip()) <= 4000, "Invalid post text.")
    result = {"text": text, "disable_link_preview": True}
    book_id = command.get("book_id")
    if book_id is not None:
        require(type(book_id) is int and book_id in catalog and catalog[book_id]["available"], "Unknown or unavailable book.")
        result["attachments"] = [keyboard(app_button("Читать в MAX", f"book_{book_id}"))]
    return result

def main():
    command = json.loads(Path(__file__).with_name("max-command.json").read_text(encoding="utf-8"))
    require(isinstance(command, dict), "Invalid command.")
    op = command.get("action")
    fields = {"check": set(), "list": {"count"}, "publish": {"text", "book_id"},
              "edit": {"mid", "expected_text_sha256", "text", "book_id"}}
    require(op in fields and set(command) <= fields[op] | {"action", "request_id"}, "Unsupported command or field.")
    request_id = command.get("request_id")
    require(isinstance(request_id, str) and re.fullmatch(r"[A-Za-z0-9_-]{8,80}", request_id), "Invalid request ID.")
    require(bool(os.environ.get("MAX_BOT_TOKEN")), "Missing MAX_BOT_TOKEN.")
    if op in {"publish", "edit"}:
        require(os.environ.get("GITHUB_RUN_ATTEMPT") == "1", "Mutation retries are disabled; inspect channel first.")
    me = api("GET", "/me")
    require(me.get("username") == bot, "Unexpected bot.")
    channel = api("GET", f"/chats/{chat}")
    require(channel.get("type") == "channel" and channel.get("title") == "Чехов в деталях | Читальня", "Unexpected channel.")
    if op == "check":
        pinned = api("GET", f"/chats/{chat}/pin").get("message")
        emit({"request_id": request_id, "action": op, "bot": bot, "channel": channel["title"], "pinned": bool(pinned)})
        return
    if op == "list":
        count = command.get("count", 10)
        require(type(count) is int and 1 <= count <= 20, "Count must be 1..20.")
        messages = api("GET", "/messages", chat_id=chat, count=count)["messages"]
        emit({"request_id": request_id, "action": op, "messages": [summary(m) for m in messages]})
        return
    desired = payload(command)
    if op == "publish":
        history = api("GET", "/messages", chat_id=chat, count=100)["messages"]
        require(not any((m.get("body", {}).get("text") or "") == desired["text"] for m in history),
                "Matching text already exists in recent history; no post sent.")
        result = api("POST", "/messages", desired, chat_id=chat)["message"]
        emit({"request_id": request_id, "action": op, "message": summary(result)})
        return
    mid = command.get("mid")
    expected = command.get("expected_text_sha256")
    require(isinstance(mid, str) and re.fullmatch(r"mid\.[A-Za-z0-9_-]{1,150}", mid), "Invalid message ID.")
    require(isinstance(expected, str) and re.fullmatch(r"[a-f0-9]{64}", expected), "Missing expected text hash.")
    messages = api("GET", "/messages", message_ids=mid)["messages"]
    require(len(messages) == 1, "Message not found.")
    original = messages[0]
    require(original.get("recipient", {}).get("chat_id") == chat, "Unexpected message channel.")
    require(original.get("sender", {}).get("user_id") == me.get("user_id") and me.get("user_id") is not None,
            "Message ownership cannot be confirmed.")
    require(summary(original)["text_sha256"] == expected, "Message changed; list again.")
    pin = api("GET", f"/chats/{chat}/pin").get("message") or {}
    require(pin.get("body", {}).get("mid") != mid, "Navigation pin cannot be edited here.")
    old = original.get("body", {}).get("attachments") or []
    require(all(a.get("type") == "inline_keyboard" for a in old), "Media edits are not supported.")
    if "book_id" not in command:
        desired["attachments"] = old
    else:
        require(not old or (len(old) == 1 and len(summary(original)["buttons"]) == 1 and
                sum(len(row) for row in old[0].get("payload", {}).get("buttons", [])) == 1),
                "Complex keyboard edits are not supported.")
    result = api("PUT", "/messages", desired, message_id=mid)
    require(result.get("success") is True, "MAX did not confirm edit.")
    verified = api("GET", "/messages", message_ids=mid)["messages"]
    require(len(verified) == 1 and summary(verified[0])["text"] == desired["text"], "Edit verification failed.")
    emit({"request_id": request_id, "action": op, "message": summary(verified[0])})

if __name__ == "__main__":
    main()
