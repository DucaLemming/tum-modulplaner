#!/usr/bin/env python3
"""Module panel: data date for every module, live seats from the seat watcher (seats.json, read through the sync token)."""
import sys
from playwright.sync_api import sync_playwright
from helpers import check, open_planner, import_plan

with sync_playwright() as p:
    br, pg = open_planner(p, "desktop")
    code = pg.evaluate("() => Object.keys(M).find(c => M[c].lim && M[c].ects)")
    import_plan(pg, "Startsemester: WiSe 2026\n\n=== Semesterplan ===\n2. Semester\n  5 ECTS   " + code + "\n")
    pg.evaluate("c => uiOpenModule(c)", code); pg.wait_for_selector(".ui-modul")
    check("Stand " in pg.locator(".ui-modul .ui-mhead").inner_text(), "head shows the TUMonline data date")
    check(pg.locator(".ui-live").count() == 0, "no live block without the seat watcher")
    seats = {"v": 2, "checked": "2026-12-02T10:03", "mods": {
        code + "|2026W": {"code": code, "term": "2026W", "planned": False, "published": True, "groups": [["PR", "Gruppe März", 30, 0], ["PR", "Gruppe Okt.", 30, 30]],
                          "procs": [["ZHP Block", "2026-09-01T00:00", "2026-12-31T23:59", "RUNNING"]], "open": True, "openUntil": "2026-12-31T23:59", "soon": "", "free": 30, "conf": 30, "tot": 60},
        code + "|2027S": {"code": code, "term": "2027S", "planned": True, "published": False, "groups": [], "procs": [], "open": False, "openUntil": "", "soon": "", "free": 0, "conf": 0, "tot": 0}}}
    pg.evaluate("s => { TUMSYNC.readFile = async () => s; document.dispatchEvent(new Event('visibilitychange')); }", seats)
    pg.wait_for_timeout(800)
    txt = pg.evaluate("() => { const e = document.querySelector('.ui-live'); if (!e) return ''; e.closest('details') && (e.closest('details').open = true); return e.innerText; }")
    check("Live geprüft 02.12. 10:03" in txt, "live block with the check time")
    check("SoSe 27 (geplant): noch keine Kurse" in txt and "Anmeldung offen bis 31.12. 23:59" in txt and "30/60 belegt, 30 frei" in txt, "per term: planned term first, open registration, seats")
    check(not pg.errs, "no page errors " + "; ".join(pg.errs[:2]))
    br.close()
print("FAILED" if check.failed else "ALL OK"); sys.exit(1 if check.failed else 0)
