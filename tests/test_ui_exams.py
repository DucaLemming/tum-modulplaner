#!/usr/bin/env python3
"""Exams with several rooms (e.g. MW0007: 5 rooms): facade, module panel, exam list, edit form.

Usage: python tests/test_ui_exams.py [--shots DIR]
"""
import pathlib, sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from helpers import check, finish, open_planner, no_hscroll, shot

C = "MW0007"


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        for size in ("desktop", "phone"):
            print(f"-- {size}")
            _, pg = open_planner(p, size, browser=br)
            x = pg.evaluate(f"PL.module('{C}').exams[0]")
            check(len(x["rooms"]) == 5 and x["room"] == "5 Räume", f"{C}: 5 rooms, summary '5 Räume' (got {x['room']!r})")
            check(x["d"] == "2027-03-01" and x["v"] == "09:00" and x["roomOwn"] == "", "date, time as in TUMonline, no own room")
            one = pg.evaluate("(() => { const c = Object.keys(M).find(k => (M[k].ex || []).some(e => (e.o || []).length === 1)); const e = PL.module(c).exams.find(e => e.rooms.length === 1); return [e.room, e.rooms[0]]; })()")
            check(one[0] == one[1], "one room: shown as is")
            pg.evaluate(f"uiModulOpen['{C}|pruefung'] = true; uiOpenModule('{C}')"); pg.wait_for_timeout(200)
            li = pg.locator("#ui .ui-modul .ui-exrow .ui-rooms li")
            check(li.count() == 5, "module panel lists all 5 rooms, one per line")
            check("Audimax" in li.nth(2).inner_text(), "room names are complete (3rd: Audimax)")
            check("5 Räume" in pg.locator("#ui .ui-modul .ui-exrow .ui-rooms").first.inner_text(), "panel header says 5 Räume")
            check(no_hscroll(pg), "no horizontal scroll")
            shot(pg, f"exams_rooms_{size}")
            # edit: change only the time, rooms must stay
            pg.locator("#ui .ui-modul .ui-exrow button", has_text="✎").first.click(); pg.wait_for_timeout(150)
            ph = pg.locator(".ui-sheet-root .ui-exform input[type=text]").get_attribute("placeholder") or ""
            check(pg.locator(".ui-sheet-root .ui-exform input[type=text]").input_value() == "" and "5 Räume" in ph, "edit form: room empty, placeholder mentions 5 Räume")
            pg.locator(".ui-sheet-root .ui-exform input[type=time]").first.fill("10:00")
            pg.locator(".ui-sheet-root .ui-exform button", has_text="Speichern").click(); pg.wait_for_timeout(200)
            y = pg.evaluate(f"PL.module('{C}').exams[0]")
            check(y["v"] == "10:00" and len(y["rooms"]) == 5, "after a time change the 5 rooms stay")
            # list row: summary + tooltip with all rooms
            pg.evaluate("uiCloseModule()")
            rooms = pg.evaluate(f"PL.module('{C}').exams[0].rooms")
            pg.evaluate("""rooms => { window._ex = PL.exams; PL.exams = s => ({ s, term: '', label: 'Test', weeks: [{ kw: 9, from: '2027-03-01', rows: [
              { code: 'MW0007', name: 'Aerodynamik des Flugzeugs 1', date: '2027-03-01', wd: 1, v: '09:00', b: '10:30', room: rooms.length + ' Räume', rooms, est: false, retake: false, clash: false, sameDay: false }] }], undated: [] }); uiNav('pruefungen/1'); uiRender(true); }""", rooms)
            pg.wait_for_timeout(200)
            m = pg.locator('#ui .ui-exl-row[data-code="MW0007"] .ui-meta[title]').first
            check("5 Räume" in m.inner_text() and m.get_attribute("title").count("\n") == 4, "list row shows 'MW0007 · 5 Räume', tooltip lists all 5")
            check(no_hscroll(pg), "no horizontal scroll in the list")
            # own exam equal to an official one is dropped; a different own exam stays
            pg.evaluate("""() => { exo['MW0850'] = { '+1': { d: '2027-03-25', v: '11:00', b: '12:30', re: false }, '+2': { d: '2027-03-26', v: '09:00', re: false } };
              exoApply1('MW0850'); }""")
            before = pg.evaluate("PL.module('MW0850').exams.length")
            n = pg.evaluate("PL.tidyExams()")
            after = pg.evaluate("PL.module('MW0850').exams.map(x => x.d + ' ' + x.v)")
            check(before == 3 and n == 1 and len(after) == 2 and "2027-03-26 09:00" in after, f"duplicate own exam removed, other own exam kept ({before} -> {after})")
            check(not pg.errs, "no page errors " + "; ".join(pg.errs[:3]))
            pg.context.close()
        br.close()
    return finish()


if __name__ == "__main__":
    sys.exit(main())
