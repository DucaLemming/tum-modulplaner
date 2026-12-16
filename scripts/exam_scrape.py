#!/usr/bin/env python3
"""Fetch all exam dates from TUMonline (read-only GETs, no login) and write data/exams.json.

Source: slc.xm.exd/exExamOffer (the list behind "Pruefungstermine und Anmeldung" of a module exam).
One record per exam date: code, sem, d (ISO date), v (start), b (end), o (all rooms), p (examiner),
a (registration window), ab (deregistration deadline), n (name). Offers without a date are kept with d = "".
Usage: python scripts/exam_scrape.py [--out data/exams.json] [--min-sem 2026S]
"""
import argparse, datetime, json, re, sys, urllib.request, urllib.error

URL = "https://campus.tum.de/tumonline/ee/rest/slc.xm.exd/exExamOffer"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/130.0 TUM-Modulplaner-Autoupdate", "Accept": "application/json", "Accept-Language": "de"}
PAGE = 500


def get(skip):
    q = f"?$orderBy=exExamDate=ascnf&$skip={skip}&$top={PAGE}"
    last = None
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(URL + q, headers=UA), timeout=90) as r:
                return json.loads(r.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            last = e
    raise SystemExit(f"fetch failed at skip={skip}: {last}")


def val(o):
    return o.get("value") if isinstance(o, dict) else o


def dmy(dt):
    """'2027-01-15T23:59:00' -> '15.01.2027, 23:59'"""
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d)", dt or "")
    return f"{m[3]}.{m[2]}.{m[1]}, {m[4]}:{m[5]}" if m else ""


def hm(t):
    return (t or "")[:5]


def sem_key(s):
    """'2026 W' -> '2026W'"""
    return re.sub(r"\s+", "", s or "")


def record(x):
    ex = []
    for pr in x.get("examPersons") or []:
        if "rüfer" in (pr.get("functionName") or ""):
            for i in pr.get("identities") or []:
                ex.append(f"{i.get('lastName', '')}, {i.get('firstName', '')}".strip(", "))
    ra, re_ = dmy(val(x.get("registrationDateStart"))), dmy(val(x.get("registrationDateEnd")))
    return {
        "code": x.get("displayCourseNumber") or "",
        "sem": sem_key(val(x.get("courseSemesterShortName"))),
        "d": val(x.get("examDate")) or "",
        "v": hm(val(x.get("examStart"))),
        "b": hm(val(x.get("examEnd"))),
        "o": [a.get("displayName", "") for a in x.get("appointments") or []],
        "p": "; ".join(ex),
        "a": f"{ra} - {re_}" if ra and re_ else "",
        "ab": dmy(val(x.get("deRegistrationEnd"))),
        "n": val(x.get("courseName")) or "",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/exams.json")
    ap.add_argument("--min-sem", default="2026S")
    a = ap.parse_args()
    offers, skip = [], 0
    while True:
        j = get(skip)
        page = j.get("examOffers") or []
        offers += page
        if len(page) < PAGE:
            break
        skip += PAGE
    total = j.get("totalCount")
    if len(offers) < 1000:
        sys.exit(f"too few offers ({len(offers)}), not writing")
    key = lambda s: (int(s[:4]), 0 if s.endswith("S") else 1) if re.match(r"\d{4}[SW]", s) else (0, 0)
    recs = [r for r in map(record, offers) if r["code"] and key(r["sem"]) >= key(a.min_sem)]
    recs.sort(key=lambda r: (r["code"], r["sem"], r["d"] or "9", r["v"]))
    out = {"fetched": datetime.date.today().isoformat(), "total": len(offers), "exams": recs}
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{len(offers)} offers (totalCount {total}), {len(recs)} kept from {a.min_sem}, {len({r['code'] for r in recs})} codes")


if __name__ == "__main__":
    main()
