"""One validated text publication with independent MAX and Telegram receipts."""

import base64
import hashlib
import json
import os
import re
from urllib.request import HTTPRedirectHandler, Request, build_opener

from daily import api as max_api, app_button, bot as max_bot, catalog, chat as max_chat, keyboard


REPO = "Sivition/max-literary-reading-room"
LEDGER = "editorial/sync-ledger.json"
PLATFORMS = ("max", "telegram")
PAIRS = {
    "chekhov": {
        "max_title": "Чехов в деталях | Читальня",
        "max_url": "https://max.ru/channel_chehov_books",
        "max_chat": max_chat,
        "max_bot": max_bot,
        "max_catalog_route": "chekhov",
        "catalog": catalog,
        "tg_channel": "chehov_books",
        "tg_chat": -1002666987577,
        "tg_bot": "ChehovReadingRoomBot",
        "tg_secret": "TG_CHEKHOV_BOT_TOKEN",
    },
}


class CommandError(Exception):
    pass


def require(condition, message):
    if not condition:
        raise CommandError(message)


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def validate(command):
    require(isinstance(command, dict), "Expected a JSON object.")
    actions = {"check": set(), "status": set(), "publish": {"text", "book_id"}}
    action = command.get("action")
    require(isinstance(action, str) and action in actions, "Unknown action.")
    require(set(command) <= {"action", "request_id", "author"} | actions[action], "Unknown command fields.")
    rid = command.get("request_id")
    require(isinstance(rid, str) and re.fullmatch(r"[A-Za-z0-9_-]{8,80}", rid), "Invalid request ID.")
    author = command.get("author")
    require(isinstance(author, str) and author in PAIRS, "Author has no configured MAX–Telegram pair.")
    if action == "publish":
        text = command.get("text")
        require(isinstance(text, str) and 0 < len(text.strip()) <= 4000, "Invalid text.")
        require(len(text.encode("utf-16-le")) // 2 <= 4096 and "\r" not in text, "Invalid text length or line endings.")
        book_id = command.get("book_id")
        require(book_id is None or (type(book_id) is int and PAIRS[author]["catalog"].get(book_id, {}).get("available")),
                "Book is unavailable in this author's catalog.")
    return command


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def request(url, label, data=None, headers=None, method=None):
    try:
        req = Request(url, method=method, data=json.dumps(data).encode() if data is not None else None,
                      headers={"Content-Type": "application/json", **(headers or {})})
        with build_opener(NoRedirect).open(req, timeout=20) as response:
            return json.load(response)
    except Exception:
        raise CommandError(label + " request failed.") from None


def telegram(config, method, data=None):
    token = os.environ.get(config["tg_secret"], "")
    require(re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", token), "Missing or invalid " + config["tg_secret"] + ".")
    response = request(f"https://api.telegram.org/bot{token}/{method}", "Telegram " + method, data or {})
    require(response.get("ok") is True and isinstance(response.get("result"), dict), "Telegram did not confirm " + method + ".")
    return response["result"]


def github(method, data=None):
    token = os.environ.get("GH_LEDGER_TOKEN")
    require(bool(token), "Missing journal access.")
    return request(f"https://api.github.com/repos/{REPO}/contents/{LEDGER}", "GitHub journal", data,
                   {"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json"}, method)


def load_ledger():
    entry = github("GET")
    ledger = json.loads(base64.b64decode(entry["content"]))
    require(ledger.get("version") == 1 and isinstance(ledger.get("requests"), dict), "Invalid journal version.")
    return ledger, entry["sha"]


def save_ledger(ledger, sha, request_id):
    body = base64.b64encode((json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode()).decode()
    response = github("PUT", {"message": "Record synchronized publication " + request_id,
                               "branch": "main", "sha": sha, "content": body})
    return response["content"]["sha"]


def preflight_max(config):
    require(bool(os.environ.get("MAX_BOT_TOKEN")), "Missing MAX_BOT_TOKEN.")
    me = max_api("GET", "/me")
    require(me.get("username") == config["max_bot"] and type(me.get("user_id")) is int, "Unexpected MAX bot.")
    chat_id = config["max_chat"]
    channel = max_api("GET", f"/chats/{chat_id}")
    require(channel.get("type") == "channel" and channel.get("title") == config["max_title"], "Unexpected MAX channel.")
    membership = max_api("GET", f"/chats/{chat_id}/members/me")
    can_write = bool({"write", "post_edit_delete_message"} & set(membership.get("permissions") or []))
    require(membership.get("user_id") == me["user_id"] and (membership.get("is_owner") is True or
            (membership.get("is_admin") is True and can_write)), "MAX bot lacks posting rights.")
    return chat_id


def preflight_telegram(config):
    me = telegram(config, "getMe")
    require(me.get("is_bot") is True and me.get("username", "").casefold() == config["tg_bot"].casefold()
            and type(me.get("id")) is int, "Unexpected Telegram bot.")
    require(me.get("has_main_web_app") is True, "Telegram bot has no confirmed Main Mini App.")
    channel = telegram(config, "getChat", {"chat_id": "@" + config["tg_channel"]})
    channel_id = channel.get("id")
    require(channel.get("type") == "channel" and channel.get("username", "").casefold() == config["tg_channel"].casefold()
            and channel_id == config["tg_chat"], "Unexpected Telegram channel.")
    member = telegram(config, "getChatMember", {"chat_id": channel_id, "user_id": me["id"]})
    require(member.get("user", {}).get("id") == me["id"] and
            (member.get("status") == "creator" or
             (member.get("status") == "administrator" and member.get("can_post_messages") is True)),
            "Telegram bot lacks posting rights.")
    return channel_id


def payloads(command, config):
    book_id = command.get("book_id")
    route = f"book_{book_id}" if book_id is not None else config["max_catalog_route"]
    button = {**app_button("Читать в MAX", route), "web_app": config["max_bot"]}
    suffix = f"?startapp={route}" if book_id is not None else "?startapp"
    return {
        "max": {"text": command["text"], "disable_link_preview": True,
                "attachments": [keyboard(button)]},
        "telegram": {"text": command["text"], "link_preview_options": {"is_disabled": True},
                     "reply_markup": {"inline_keyboard": [[{
                         "text": "Читать в Telegram", "url": "https://t.me/" + config["tg_bot"] + suffix,
                     }]]}},
    }


def send_max(payload, channel_id, config):
    message = max_api("POST", "/messages", payload, chat_id=channel_id)["message"]
    body = message.get("body", {})
    actual = [button for row in (body.get("attachments") or []) if row.get("type") == "inline_keyboard"
              for group in row.get("payload", {}).get("buttons", []) for button in group]
    desired = payload["attachments"][0]["payload"]["buttons"][0][0]
    require(message.get("recipient", {}).get("chat_id") == channel_id and body.get("mid") and
            body.get("text") == payload["text"] and len(actual) == 1 and
            all(actual[0].get(key) == desired[key] for key in ("type", "text", "payload")),
            "MAX receipt could not be verified.")
    receipt = {"message_id": body["mid"], "channel_url": config["max_url"]}
    url = message.get("url")
    if isinstance(url, str) and url.startswith("https://max.ru/"):
        receipt["post_url"] = url
    return receipt


def send_telegram(payload, channel_id, config):
    message = telegram(config, "sendMessage", {"chat_id": channel_id, **payload})
    mid = message.get("message_id")
    require(message.get("chat", {}).get("id") == channel_id and type(mid) is int and mid > 0 and
            message.get("text") == payload["text"] and message.get("reply_markup") == payload["reply_markup"],
            "Telegram receipt could not be verified.")
    return {"message_id": mid, "post_url": f"https://t.me/{config['tg_channel']}/{mid}"}


def check_pair(config, platforms):
    results = {}
    for platform, connect in (("max", preflight_max), ("telegram", preflight_telegram)):
        if platform not in platforms:
            continue
        try:
            results[platform] = {"ready": True, "channel_id": connect(config)}
        except (CommandError, SystemExit) as exc:
            results[platform] = {"ready": False, "reason": str(exc)}
    return results


def publish(command, ledger, sha, config):
    rid, author = command["request_id"], command["author"]
    posts = ledger["requests"]
    text_hash = digest(command["text"])
    fingerprint = {"author": author, "text_sha256": text_hash, "book_id": command.get("book_id")}
    entry = posts.get(rid)
    if entry:
        require(all(entry[key] == value for key, value in fingerprint.items()), "Request ID belongs to another post.")
    else:
        require(not any(row["author"] == author and row["text_sha256"] == text_hash for row in posts.values()),
                "This text already has a request. Inspect its receipt first.")
        entry = {**fingerprint, "delivery": {name: {"state": "waiting"} for name in PLATFORMS}}
    if all(part["state"] == "sent" for part in entry["delivery"].values()):
        return {"status": "published", "delivery": entry["delivery"]}
    require(not any(part["state"] == "uncertain" for row in posts.values() if row["author"] == author
                    for part in row["delivery"].values()), "Uncertain delivery. Reconcile channel history before sending.")
    waiting = [name for name in PLATFORMS if entry["delivery"][name]["state"] == "waiting"]
    capabilities = check_pair(config, waiting)
    if not all(result["ready"] for result in capabilities.values()):
        return {"status": "blocked", "checks": capabilities, "delivery": entry["delivery"]}
    payload = payloads(command, config)
    if "max" in waiting:
        history = max_api("GET", "/messages", chat_id=capabilities["max"]["channel_id"], count=100)["messages"]
        require(not any((msg.get("body", {}).get("text") or "") == command["text"] for msg in history),
                "This text already exists in recent MAX history. Nothing sent.")
    posts[rid] = entry
    for name in waiting:
        entry["delivery"][name] = {"state": "uncertain"}
        sha = save_ledger(ledger, sha, rid)
        send = send_max if name == "max" else send_telegram
        try:
            receipt = send(payload[name], capabilities[name]["channel_id"], config)
        except (Exception, SystemExit):
            # A network or verification error may follow a successful write.
            return {"status": "uncertain", "delivery": entry["delivery"]}
        entry["delivery"][name] = {"state": "sent", **receipt}
        sha = save_ledger(ledger, sha, rid)
    return {"status": "published", "delivery": entry["delivery"]}


def main():
    result = {"status": "error"}
    try:
        require(os.environ.get("GITHUB_REPOSITORY") == REPO and os.environ.get("GITHUB_REF") == "refs/heads/main",
                "Unexpected workflow repository or branch.")
        command = validate(json.loads(os.environ["SYNC_COMMAND"]))
        result.update(request_id=command["request_id"], action=command["action"], author=command["author"])
        config = PAIRS[command["author"]]
        if command["action"] == "check":
            checks = check_pair(config, PLATFORMS)
            result.update(status="ready" if all(check["ready"] for check in checks.values()) else "blocked", checks=checks)
        else:
            ledger, sha = load_ledger()
            if command["action"] == "status":
                entry = ledger["requests"].get(command["request_id"])
                require(entry is None or entry["author"] == command["author"], "Request belongs to another author.")
                result.update(status="found" if entry else "not_found", delivery=entry["delivery"] if entry else {})
            else:
                require(os.environ.get("GITHUB_RUN_ATTEMPT") == "1", "Use status instead of rerunning a write job.")
                result.update(publish(command, ledger, sha, config))
    except (CommandError, SystemExit) as exc:
        result["reason"] = str(exc)
    except Exception:
        result["reason"] = "Unexpected failure. Inspect the journal before any repeat."
    print("SYNC_RESULT " + json.dumps(result, ensure_ascii=False))
    return result["status"] in {"ready", "found", "not_found", "published"} or result.get("action") == "check"


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
