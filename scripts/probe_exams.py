#!/usr/bin/env python3
"""One-off probe: dump the exam part of the TUMonline module detail (light) resource. Read-only GETs, no login."""
import json, urllib.request, urllib.error
R = "https://campus.tum.de/tumonline/ee/rest/"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/130.0", "Accept": "application/json", "Accept-Language": "de"}
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:300]
out = {}
mid = 1620864
for yid in (1623, 1624, 1622):
    st, b = get(R + f"slc.cm.reg/student/modules/detail/light/{mid}/study-year/{yid}")
    out[f"year{yid}"] = [st, len(b)]
    if st != 200: continue
    j = json.loads(b)
    found = []
    def walk(o, path=""):
        if isinstance(o, dict):
            for k, v in o.items():
                p = path + "/" + k
                if "xam" in k or "rüf" in k:
                    found.append([p, json.dumps(v, ensure_ascii=False)[:2500]])
                else:
                    walk(v, p)
        elif isinstance(o, list):
            for i, v in enumerate(o[:40]): walk(v, f"{path}[{i}]")
    walk(j)
    out[f"year{yid}_found"] = found[:25]
    out[f"year{yid}_links"] = [l.get("href") for l in j.get("link", [])][:30] if isinstance(j, dict) else []
    if yid == 1623: out["raw_head"] = b[:3000]
json.dump(out, open("probe.json", "w"), ensure_ascii=False, indent=1)
print("done")
