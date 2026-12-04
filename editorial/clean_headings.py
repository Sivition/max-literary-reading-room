"""Audit all reading files and remove unambiguous duplicate display headings."""
from pathlib import Path
import argparse
import json
import re
from collections import Counter

root = Path(__file__).resolve().parents[1] / "docs"
catalog = json.loads((root / "data/catalog.json").read_text(encoding="utf-8"))
author = re.compile(
    r"^(?:Чехов\s+(?:Антон(?:\s+Павлович)?|А\s*\.\s*П\s*\.)|"
    r"(?:Антон(?:\s+Павлович)?|А\s*\.\s*П\s*\.)\s*Чехов)"
    r"(?:\s*\n\s*|[ \t]+)", re.I
)
aliases = {
    130:["Забыл!!"], 134:['Календарь "Будильника" на 1882 год. Март - апрель'],
    136:["Свидание хотя и состоялось, но..."], 143:["Который из трех?"],
    151:["Идиллия - увы и ах!"], 170:["Темною ночью"], 222:["Сон репортера"],
    261:["В приюте для неизлечимо больных и престарелых"], 264:["Брак по расчету"],
    299:["Безнадежный"], 331:["Не судьба !"], 406:["Актерская гибель"], 483:["Tccc!.."],
}
verified_starts = {
    1:"Гимназическое, стихотворения, записи в альбомах, рисунки и др",
    2:"Записная книжка I* Оборот форзаца.",
    119:"Контора объявлений Антоши Ч. для удобства",
    616:"Сара Бернар* Побывавшая",
}
uppercase_headings = {28,38,39,116,302,316,319,330,336,348,350,430,432,442,471,486,488}

def title_pattern(title):
    title = re.sub(r"\s*\(\d{4}\)$","",title).strip('«»"')
    return r"[«\"]?" + r"\s+".join(map(re.escape,title.split())) + r"[»\"]?"

def clean(item,text):
    marker = verified_starts.get(item["id"])
    if marker and text.startswith(("Антон Павлович Чехов Полное собрание","Чехов Антон Павлович Контора объявлений")):
        assert text.index(marker)<280
        return text[text.index(marker):]
    titles = [item["title"], *aliases.get(item["id"],[])]
    patterns = [title_pattern(title) for title in titles]
    alternatives = "(?:"+"|".join(patterns)+")"
    standalone = re.compile("^"+alternatives+r"[ \t]*\n(?:[ \t]*\n)+",re.I)
    with_author = re.compile("^"+alternatives+r"(?=\s)\s+",re.I)
    # Author/title pairs are safe to remove. A second identical word can be
    # the start of the actual story (e.g. «Ванька Жуков»).
    current = text.lstrip("\ufeff\n")
    for _ in range(4):
        lead = author.match(current)
        if lead:
            title = with_author.match(current[lead.end():])
            if not title:
                break
            current = current[lead.end()+title.end():]
            continue
        title = standalone.match(current)
        if not title and item["id"] in uppercase_headings:
            title = with_author.match(current)
            if title and not title.group().isupper():
                title = None
        if not title:
            break
        current = current[title.end():]
    return current if current!=text.lstrip("\ufeff\n") else text

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write",action="store_true")
    args = parser.parse_args()
    counts = Counter()
    for item in catalog:
        if not item["available"]:
            continue
        path = root / item["textPath"]
        text = path.read_text(encoding="utf-8")
        result = clean(item,text)
        counts["checked"]+=1
        if result!=text:
            assert len(result.strip())>40 and text.endswith(result), item["id"]
            counts["cleaned"]+=1
            if args.write:
                path.write_text(result,encoding="utf-8",newline="\n")
        if author.match(result):
            counts["needs_review"]+=1
            print(item["id"],item["title"],repr(result[:110]))
    print(dict(counts))
