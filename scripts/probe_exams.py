#!/usr/bin/env python3
"""One-off probe: open TUMonline pages for MW0007 in a headless browser and record every REST call
and which response mentions exam data (read-only, no login). Writes probe.json."""
import json
from playwright.sync_api import sync_playwright

PAGES = [
    "https://campus.tum.de/tumonline/ee/ui/ca2/app/desktop/#/slc.cm.reg/student/modules/detail/light/1620864/study-year/1623",
    "https://campus.tum.de/tumonline/ee/ui/ca2/app/desktop/#/slc.tm.cp/student/courses/950940864",
]
KEYS = ["Burmester", "2027-03-01", "01.03.2027", "Prüfung", "exam", "Exam"]
out = {"pages": {}}
with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(locale="de-DE", user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36 TUM-Modulplaner-Probe")
    for url in PAGES:
        calls = []
        pg = ctx.new_page()
        def on_resp(r, calls=calls):
            u = r.url
            if "/rest/" not in u and "/pl/" not in u: return
            try: body = r.text()
            except Exception: body = ""
            calls.append({"url": u, "status": r.status, "len": len(body), "hits": [k for k in KEYS if k in body], "head": body[:300] if any(k in body for k in KEYS[:3]) else ""})
        pg.on("response", on_resp)
        try:
            pg.goto(url, wait_until="networkidle", timeout=60000); pg.wait_for_timeout(4000)
            # open anything that looks like an exam tab or section
            for t in ["Prüfungen", "Prüfung", "Exams", "Examinations", "Prüfungstermine"]:
                loc = pg.get_by_text(t, exact=False)
                if loc.count():
                    try: loc.first.click(timeout=3000); pg.wait_for_timeout(4000)
                    except Exception: pass
            text = pg.inner_text("body")[:6000]
        except Exception as e:
            text = "ERR " + str(e)
        out["pages"][url] = {"calls": calls, "text": text}
        pg.close()
    br.close()
json.dump(out, open("probe.json", "w"), ensure_ascii=False, indent=1)
print({u: len(v["calls"]) for u, v in out["pages"].items()})
