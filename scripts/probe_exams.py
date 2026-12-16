#!/usr/bin/env python3
"""One-off probe: find TUMonline's REST endpoints for exam dates (read-only GETs, no login). Writes probe.json."""
import json, re, urllib.request, urllib.error, urllib.parse

B = "https://campus.tum.de/tumonline/"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/130.0 TUM-Modulplaner-Probe", "Accept-Language": "de"}
out = {"bundles": [], "endpoints": [], "tries": {}}

def get(url, accept="application/json"):
    req = urllib.request.Request(url, headers=dict(UA, Accept=accept))
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:400]
    except Exception as e:
        return 0, str(e)

IDX = B + "ee/ui/ca2/app/desktop/"
st, html = get(IDX, "text/html")
out["index"] = [st, html[:300]]
seen, files = set(), [urllib.parse.urljoin(IDX, s) for s in re.findall(r'src="([^"]+\.js)"', html)]
def scan(js):
    for m in re.findall(r"slc\.[a-z]+\.[a-z]+[A-Za-z0-9/._{}$:-]*", js):
        if m not in seen:
            seen.add(m); out["endpoints"].append(m)
done = set()
while files and len(done) < 400:
    u = files.pop(0)
    if u in done: continue
    done.add(u)
    st2, js = get(u, "*/*")
    out["bundles"].append([u[-70:], st2, len(js)])
    if st2 != 200: continue
    scan(js)
    if "runtime" in u:   # webpack chunk map: {id:"hash"} -> id.hash.js
        for a, b in re.findall(r'(\d+):"([0-9a-f]{16})"', js):
            files.append(urllib.parse.urljoin(IDX, f"{a}.{b}.js"))
out["endpoints"] = sorted(out["endpoints"])
R = B + "ee/rest/"
MOD = R + "slc.cm.reg/student/modules/detail/"
mid = 1620864   # MW0007 Aerodynamik des Flugzeugs 1
st, j = get(MOD + f"{mid}/availableSemesters")
tid = None
try:
    for r in json.loads(j)["resource"]:
        s = r["content"]["selectableSemesterLibDto"]
        if (s.get("optionText") or {}).get("value") == "2026W": tid = s["id"]
except Exception as e:
    out["tidErr"] = str(e)
cids = []
if tid:
    st, l = get(MOD + f"{mid}/{tid}/courseGroupings/courses")
    for node in [r["content"]["cmNodeListItemDto"] for r in json.loads(l).get("resource", [])]:
        st, c = get(MOD + f"{mid}/{tid}/courseGroupings/courses/{node['id']}")
        for r in json.loads(c).get("resource", []):
            d = r["content"].get("coPersonalCourseDetailsDto")
            if d: cids.append(d["id"])
out["mid"], out["tid"], out["cids"] = mid, tid, cids
cand = []
for cid in cids[:2]:
    cand += [R + f"slc.tm.cp/student/courses/{cid}/exams", R + f"slc.tm.cp/student/courses/{cid}/examinations", R + f"slc.tm.cp/student/courses/{cid}",
             R + f"slc.xm.ex/exams?courseId={cid}", R + f"slc.xm.exr/student/exams/course/{cid}"]
cand += [MOD + f"{mid}/{tid}/exams", MOD + f"{mid}/{tid}/examinations", MOD + f"{mid}/exams", R + f"slc.cm.reg/student/modules/{mid}/exams"]
for ep in out["endpoints"][:60]:
    e2 = ep.replace("{courseId}", str(cids[0]) if cids else "0").replace("{moduleId}", str(mid)).replace("{termId}", str(tid))
    if "{" not in e2 and "$" not in e2: cand.append(R + e2)
st, body = get(R + f"slc.tm.cp/student/courses/{cids[0]}") if cids else (0, "")
try:
    out["courseLinks"] = [[l.get("rel"), l.get("href"), l.get("name")] for l in json.loads(body).get("link", [])]
    for r_ in json.loads(body).get("resource", []):
        for l in r_.get("link", []): out["courseLinks"].append([l.get("rel"), l.get("href"), l.get("name")])
except Exception as e:
    out["courseLinksErr"] = str(e)
out["courseBody"] = body[:4000]
xm = [e for e in out["endpoints"] if re.search(r"exam|xm\.|pruef|prüf", e, re.I)]
out["examEndpoints"] = xm
for e in xm[:40]:
    e2 = re.sub(r"\{[^}]*course[^}]*\}", str(cids[0]) if cids else "0", e, flags=re.I)
    e2 = re.sub(r"\{[^}]*module[^}]*\}", str(mid), e2, flags=re.I)
    if "{" not in e2 and "$" not in e2: cand.append(R + e2)
for u in cand:
    st, body = get(u)
    out["tries"][u] = [st, body[:700]]
json.dump(out, open("probe.json", "w"), ensure_ascii=False, indent=1)
print(len(out["endpoints"]), "endpoint names;", sum(1 for v in out["tries"].values() if v[0] == 200), "tries with 200")
