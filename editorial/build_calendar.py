"""Build a dated, duplicate-free calendar from the Chekhov catalogue."""
from datetime import date, timedelta
import json
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[1]
catalog = json.loads((root / "docs/data/catalog.json").read_text(encoding="utf-8"))
handwritten = json.loads((root / "editorial/chekhov.json").read_text(encoding="utf-8"))
by_id = {item["id"]: item for item in catalog if item["available"]}
start = date.fromisoformat(sys.argv[1])
end = date.fromisoformat(sys.argv[2])

def minutes(item):
    return max(1, round(item["chars"]/1100))

def excerpt(item):
    path = root / "docs" / item["textPath"]
    text = " ".join(path.read_text(encoding="utf-8-sig").split())
    prefix = r"^(?:Антон(?: Павлович)? Чехов|Чехов Антон Павлович|А\.?\s*П\.?\s*Чехов)\s*"
    title = re.sub(r"\s*\(\d{4}\)$","",item["title"]).strip('«»"')
    for _ in range(3):
        text = re.sub(prefix,"",text,flags=re.I)
        if title and text.casefold().startswith(title.casefold()+" "):
            text = text[len(title):].lstrip()
    text = re.sub(r"^(?:[IVX]{1,5}[.]?)\s+","",text)
    sample = text[:620]
    for part in re.split(r"(?<=[.!?…])\s+(?=[А-ЯЁ«“—])",sample):
        if (55<=len(part)<=190 and part[-1] in ".!?…" and re.search("[а-яё]",part)
            and not re.search(r"издатель|электронн|https?://|ISBN|оглавлени|авторские права",part,re.I)):
            return part.strip(" «»")
    return ""

def canon(item):
    return re.sub(r"[^а-я0-9]", "", re.sub(r"\s*\(\d{4}\)$","",item["title"].lower().replace("ё","е")))

used = {canon(by_id[book_id]) for book_id,_ in handwritten}
pools = {"short":[], "medium":[], "weekend":[]}
for item in by_id.values():
    if item["category"] not in ("stories","novellas"):
        continue
    duration = minutes(item)
    if not 3<=duration<=100 or not canon(item):
        continue
    quote = excerpt(item)
    if not quote:
        continue
    bucket = "short" if duration<=9 else ("medium" if duration<=23 else "weekend")
    pools[bucket].append((item,quote))
for bucket in pools.values():
    bucket.sort(key=lambda pair:(-(pair[0]["id"]*149%631),pair[0]["id"]))

calendar = []
for index in range((end-start).days+1):
    day = start + timedelta(days=index)
    if index < len(handwritten):
        book_id, teaser = handwritten[index]
        item = by_id[book_id]
        excerpt_flag = False
    else:
        bucket = "weekend" if day.weekday()==6 else ("medium" if day.weekday() in (2,5) else "short")
        for pool in (pools[bucket],pools["medium"],pools["short"]):
            pair = next((p for p in pool if canon(p[0]) not in used),None)
            if pair:
                break
        if not pair:
            raise SystemExit(f"Недостаточно уникальных произведений: {day}")
        item,teaser = pair
        excerpt_flag = True
        used.add(canon(item))
    calendar.append(dict(date=day.isoformat(),id=item["id"],minutes=minutes(item),
                         teaser=teaser,excerpt=excerpt_flag))

out = root / "docs/data/daily-calendar.json"
out.write_text(json.dumps(calendar,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("Calendar:",len(calendar),calendar[0]["date"],calendar[-1]["date"])
