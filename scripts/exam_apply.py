#!/usr/bin/env python3
"""Writes the exam dates of data/exams.json (scripts/exam_scrape.py) into the DATA literal of the planner.

Per module in the planner: if TUMonline has dated exams for it (semester 2026W or later), the module's `ex`
list is replaced by them (all rooms in `o`) and `exs` is cleared. Modules without dated offers keep what they have. The examiner is not in the bulk list: the known one is kept.
Everything else in the file stays byte-identical. Prints what changed.

Usage: python scripts/exam_apply.py <planner.html> [data/exams.json]
Exit code 0 (also when nothing changed), 1 on error.
"""
import json, pathlib, sys

FIELDS = ("d", "v", "b", "o", "p", "a", "ab", "n")
MIN_SEM = (2026, 1)   # 2026W


def sem_ok(s):
    return len(s) == 5 and s[:4].isdigit() and (int(s[:4]), 0 if s[4] == "S" else 1) >= MIN_SEM


def main(path, exams_path):
    h = pathlib.Path(path).read_text(encoding="utf-8")
    i = h.index("const DATA=") + len("const DATA=")
    D, n = json.JSONDecoder().raw_decode(h[i:])
    raw = h[i:i + n]
    assert json.dumps(D, ensure_ascii=False, separators=(",", ":")) == raw, "DATA does not round-trip, refusing to write"
    X = json.load(open(exams_path, encoding="utf-8"))
    by = {}
    for r in X["exams"]:
        if r["d"] and sem_ok(r["sem"]):
            by.setdefault(r["code"], []).append(r)
    M, changed, added = D["modules"], [], []
    for c, m in M.items():
        new = [{k: r[k] for k in FIELDS} for r in sorted(by.get(c, []), key=lambda r: (r["d"], r["v"]))]
        if not new:
            continue
        old = m.get("ex") or []
        for k, x in enumerate(new):   # the bulk list has no examiner: keep the known one (same date, else same position)
            if not x["p"]:
                src = next((y for y in old if y.get("d") == x["d"]), old[k] if k < len(old) else None)
                x["p"] = (src or {}).get("p", "")
        if old == new and not m.get("exs"):
            continue
        (changed if old else added).append((c, [(x["d"], x["v"], len(x.get("o") or [])) for x in old], [(x["d"], x["v"], len(x["o"])) for x in new]))
        m["ex"], m["exs"] = new, None
    out = json.dumps(D, ensure_ascii=False, separators=(",", ":"))
    if out != raw:
        pathlib.Path(path).write_text(h[:i] + out + h[i + n:], encoding="utf-8")
    print(f"Pruefungstermine (TUMonline, Stand {X['fetched']}): {len(changed)} Module geaendert, {len(added)} neu")
    for c, o, nw in changed:
        print(f"  {c}: {[a for a, _, _ in o]} -> {[a for a, _, _ in nw]}")
    for c, _, nw in added[:40]:
        print(f"  {c}: neu {[a for a, _, _ in nw]}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else str(pathlib.Path(__file__).resolve().parent.parent / "data" / "exams.json"))
