#!/usr/bin/env python3
"""Prüfungen: rows, order, Ohne Termin, tags, row tap, phone without calendar, empty semester.

Usage: python tests/test_ui_pruefungen.py [--shots DIR]
"""
import pathlib, sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from helpers import check, finish, open_planner, example_plan, import_plan, no_hscroll, shot

ROWS = "#ui .ui-exl .ui-exl-row"


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        for size in ("desktop", "phone"):
            print(f"-- {size}")
            _, pg = open_planner(p, size, browser=br)
            import_plan(pg, example_plan(pg))
            s = pg.evaluate("[1, 2, 3].find(s => PL.exams(s).weeks.length) || 1")
            pg.evaluate(f"uiNav('pruefungen/{s}')"); pg.wait_for_timeout(200)
            X = pg.evaluate(f"PL.exams({s})")
            n = sum(len(w["rows"]) for w in X["weeks"])
            check(pg.locator(ROWS).count() == n and n > 0, f"semester {s}: {n} rows = dated exams")
            dates = pg.locator(ROWS).evaluate_all("L => L.map(e => e.dataset.date)")
            check(dates == sorted(dates), "rows in date order")
            und = pg.locator("#ui .ui-ex-undated .ui-exl-row").count()
            check(und == len(X["undated"]), f"Ohne Termin lists {und} undated")
            fl = pg.evaluate(f"PL.exams({s}).weeks.flatMap(w => w.rows).every(r => r.own === false && r.changed === false)")
            check(fl, "rows carry own/changed flags (false without own entries)")
            code = pg.evaluate(f"PL.exams({s}).weeks[0].rows[0].code"); key = pg.evaluate(f"PL.module('{code}').exams.find(x => x.d).key")
            pg.evaluate(f"PL.examSave('{code}', '{key}', {{ d: PL.module('{code}').exams.find(x => x.d).d, v: '07:00', b: '', room: '' }})")
            pg.evaluate(f"uiNav('pruefungen/{s}')"); pg.evaluate("uiRender(true)"); pg.wait_for_timeout(200)
            check(pg.locator("#ui .ui-exl-row.ui-exl-own .ui-tag-own").count() >= 1 and "geändert" in pg.locator("#ui .ui-exl-row.ui-exl-own").first.inner_text(), "changed exam is marked in the list")
            pg.evaluate(f"PL.examReset('{code}', '{key}')"); pg.evaluate("uiRender(true)"); pg.wait_for_timeout(150)
            check(pg.locator("#ui .ui-exl-row.ui-exl-own").count() == 0, "mark disappears after reset")
            pg.locator(ROWS).first.click(); pg.wait_for_timeout(150)
            check(pg.locator("#ui .ui-modul").is_visible() and pg.locator('#ui .ui-modul .ui-sec[data-sec="pruefung"]').get_attribute("open") is not None, "row tap opens the module panel at Prüfung")
            pg.evaluate("uiCloseModule()"); pg.wait_for_timeout(100)
            check(pg.locator("#ui .ui-ex-view").count() == 1, "Liste | Kalender toggle on " + size)
            pg.locator("#ui .ui-ex-view button", has_text="Kalender").click(); pg.wait_for_timeout(150)
            check(pg.locator("#ui .ui-tg .ui-ev").count() >= 1 and pg.locator("#ui .ui-tg-col").count() == (1 if size == "phone" else pg.locator("#ui .ui-tg-col").count()), "Kalender shows the exam grid (phone: one day)")
            if size == "phone":
                check(pg.locator("#ui .ui-wk-days").count() == 1, "phone calendar: day switch")
            pg.locator("#ui .ui-ex-view button", has_text="Liste").click(); pg.wait_for_timeout(100)
            pg.evaluate("""() => { window._ex = PL.exams; PL.exams = s => ({ s, term: '', label: 'Test', weeks: [{ kw: 7, from: '2027-02-15', rows: [
              { code: 'A1', name: 'Test A', date: '2027-02-15', wd: 1, v: '08:00', b: '09:30', room: '', est: true, retake: false, clash: false, sameDay: false },
              { code: 'B2', name: 'Test B', date: '2027-02-16', wd: 2, v: '10:00', b: '', room: 'MW 2001', est: false, retake: true, clash: true, sameDay: true }] }], undated: [] }); uiRender(true); }""")
            t = pg.locator("#ui .ui-exl").inner_text()
            check("geschätzt" in t and "↻ Wiederholung" in t and "gleicher Tag" in t, "tags geschätzt, ↻ Wiederholung, gleicher Tag shown")
            check(pg.locator("#ui .ui-exl-row.ui-exl-re").count() == 1, "retake row is marked (hatched)")
            pg.locator("#ui .ui-ex-view button", has_text="Kalender").click(); pg.wait_for_timeout(100)
            if size == "phone":
                pg.locator("#ui .ui-wk-days button", has_text="Di").click(); pg.wait_for_timeout(100)
            check(pg.locator("#ui .ui-tg .ui-ev.ui-ev-retake").count() == 1 and "Wdh." in pg.locator("#ui .ui-tg .ui-ev.ui-ev-retake").inner_text(), "retake marked in the calendar")
            pg.locator("#ui .ui-ex-view button", has_text="Liste").click(); pg.wait_for_timeout(100)
            pg.evaluate("PL.exams = s => ({ s, term: '', label: 'Test', weeks: [], undated: [] }); uiRender(true)")
            check("Keine Prüfungstermine bekannt." in pg.locator("#ui .ui-s-pruefungen").inner_text(), "empty semester: Keine Prüfungstermine bekannt.")
            pg.evaluate("PL.exams = window._ex; uiRender(true)")
            check(no_hscroll(pg), "no horizontal scroll")
            shot(pg, f"pruefungen_{size}")
            check(not pg.errs, "no page errors " + "; ".join(pg.errs[:3]))
            pg.context.close()
        br.close()
    return finish()


if __name__ == "__main__":
    sys.exit(main())
