"""Daily scholarship link check for SkillBridge AI.
Reads scholarships.json, tests every official link, and writes
scholarships-status.json (today's date + OK / not OK per scholarship).
The website reads that file and shows 'Link checked <date>' on each card.
To add a scholarship: add an entry to scholarships.json (same fields) and commit.
"""
import json, ssl, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))
UA = {"User-Agent": "Mozilla/5.0 (SkillBridge-AI link checker)"}

def check(url):
    ctx = ssl.create_default_context()
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, headers=UA, method=method)
            with urllib.request.urlopen(req, timeout=25, context=ctx) as r:
                return True, r.status
        except urllib.error.HTTPError as e:
            # 403/405/429 usually mean the site blocks bots, not that it is down
            if e.code in (401, 403, 405, 429):
                return True, e.code
            if method == "GET":
                return False, e.code
        except Exception:
            if method == "GET":
                return False, 0
    return False, 0

def main():
    items = json.load(open("scholarships.json", encoding="utf-8"))
    out = {}
    for it in items:
        ok, code = check(it["l"])
        out[it["id"]] = {"ok": ok, "code": code}
        print(("OK  " if ok else "FAIL"), code, it["l"])
    now = datetime.now(IST)
    json.dump({"updated": now.strftime("%d %b %Y"), "iso": now.isoformat(timespec="minutes"),
               "total": len(items), "ok": sum(v["ok"] for v in out.values()), "items": out},
              open("scholarships-status.json", "w", encoding="utf-8"), indent=1)

if __name__ == "__main__":
    main()
