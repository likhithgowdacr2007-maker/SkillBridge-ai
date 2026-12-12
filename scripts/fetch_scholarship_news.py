"""Live scholarship alerts for SkillBridge AI (runs daily in GitHub Actions).

Reads public Google News RSS searches for Indian scholarship news and writes scholarships-live.json.
Only the headline, the publisher's name, the date and a link back to the article are stored - never article text.
Where a headline states a last date ("last date extended to 15 December") it is turned into a deadline so that
the website can show Open / Closing soon and hide closed items by itself.
It does NOT scrape Buddy4Study or any other scholarship site. If every source fails, the previous file is kept.
"""
import json, re, sys, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone, date

IST = timezone(timedelta(hours=5, minutes=30))
UA = {"User-Agent": "Mozilla/5.0 (compatible; SkillBridgeAI-feed/1.0)"}
QUERIES = [
    "scholarship last date India students",
    "scholarship 2026-27 apply online",
    "NSP National Scholarship Portal",
    "Karnataka scholarship students",
    "AICTE scholarship",
    "scholarship for girl students India",
]
MONTHS = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
KEY = r"(?:last\s+date|deadline|apply\s+(?:by|before|till|until)|extended\s+(?:to|till|until)|closes?\s+on|till|until|by)"
GAP = r"(?:\s*[:\-\u2013]\s*|\s+(?:(?:to\s+apply|to\s+register|to\s+submit|for\s+\w+|is|was|has\s+been|extended|now|till|until|to|on|by|the)\b\s*)+|\s+)?"
D1 = re.compile(KEY + GAP + r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\b(?:\s*,?\s*(\d{4}))?", re.I)
D2 = re.compile(KEY + GAP + r"([A-Za-z]{3,9})\s+(\d{1,2})(?:st|nd|rd|th)?\b(?:\s*,?\s*(\d{4}))?", re.I)
RELEVANT = re.compile(r"scholarship|fellowship|stipend", re.I)

FULL = {"january":1,"february":2,"march":3,"april":4,"may":5,"june":6,"july":7,"august":8,"september":9,"october":10,"november":11,"december":12,
        "jan":1,"feb":2,"mar":3,"apr":4,"jun":6,"jul":7,"aug":8,"sep":9,"sept":9,"oct":10,"nov":11,"dec":12}

def mon(s):
    return FULL.get(s.lower())

def extract_deadline(title, pub):
    """Return an ISO date found after words like 'last date', or None. pub is a date."""
    for rx, order in ((D1, "dm"), (D2, "md")):
        for m in rx.finditer(title):
            a, b, y = m.group(1), m.group(2), m.group(3)
            d, mo = (a, mon(b)) if order == "dm" else (b, mon(a))
            if not mo:
                continue
            try:
                day = int(d)
                year = int(y) if y else pub.year
                dt = date(year, mo, day)
                if not y and dt < pub - timedelta(days=30):
                    dt = date(year + 1, mo, day)
                return dt.isoformat()
            except ValueError:
                continue
    return None

def clean_title(t, src):
    t = re.sub(r"\s+", " ", t or "").strip()
    if src and t.endswith(" - " + src):
        t = t[: -len(src) - 3].strip()
    return t

def parse_rss(xml_text):
    out = []
    root = ET.fromstring(xml_text)
    for it in root.iter("item"):
        src_el = it.find("source")
        src = (src_el.text or "").strip() if src_el is not None else ""
        title = clean_title(it.findtext("title"), src)
        link = (it.findtext("link") or "").strip()
        try:
            pub = datetime.strptime((it.findtext("pubDate") or "")[:25].strip(), "%a, %d %b %Y %H:%M:%S").date()
        except ValueError:
            continue
        if title and link.startswith("https://") and RELEVANT.search(title):
            out.append({"t": title, "src": src or "News", "l": link, "pd": pub.isoformat()})
    return out

def fetch(q):
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": q + " when:30d", "hl": "en-IN", "gl": "IN", "ceid": "IN:en"})
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def build(items, today):
    seen, keep = set(), []
    for x in items:
        key = re.sub(r"[^a-z0-9]+", " ", x["t"].lower()).strip()[:80]
        if key in seen:
            continue
        seen.add(key)
        pub = date.fromisoformat(x["pd"])
        if (today - pub).days > 45:
            continue
        e = extract_deadline(x["t"], pub)
        if e and e < today.isoformat():
            continue                      # closed: do not show
        if e:
            x["e"] = e
        keep.append(x)
    keep.sort(key=lambda x: (0 if x.get("e") else 1, x.get("e", ""), "".join(chr(255 - ord(c)) for c in x["pd"])))
    return keep[:60]

def main():
    today = datetime.now(IST).date()
    items, srcs = [], []
    for q in QUERIES:
        try:
            got = parse_rss(fetch(q)); items += got
            srcs.append({"name": q, "ok": True, "count": len(got)}); print("OK  ", len(got), q)
        except Exception as ex:
            srcs.append({"name": q, "ok": False, "count": 0}); print("FAIL", q, ex)
    if not items:
        print("No items from any source; keeping the previous scholarships-live.json"); return 0
    out = {"updated": today.strftime("%d %b %Y"), "iso": datetime.now(IST).isoformat(timespec="minutes"),
           "sources": srcs, "items": build(items, today)}
    json.dump(out, open("scholarships-live.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote", len(out["items"]), "items")
    return 0

if __name__ == "__main__":
    sys.exit(main())
