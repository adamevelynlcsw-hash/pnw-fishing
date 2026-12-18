#!/usr/bin/env python3
"""Turn the fishing page's saved data into plans/ and log/ files.

Usage: python3 tools/export.py DUMP_DIR REPO_DIR
DUMP_DIR holds JSON lists exported from the page's database:
  trips.json, dayout.json, updates.json, catches.json, favs.json
Each list item is {"id": ..., "data": {...}} (as the db list tool returns),
or a plain object. Missing files are skipped. The home pin is never read.
"""
import csv, html, json, os, re, sys

def load(d, name):
    p = os.path.join(d, name)
    if not os.path.exists(p):
        return []
    raw = json.load(open(p))
    if isinstance(raw, dict):
        raw = raw.get("docs", [raw])
    out = []
    for x in raw:
        if isinstance(x, dict) and "data" in x and isinstance(x["data"], dict):
            item = dict(x["data"]); item.setdefault("id", x.get("id"))
            out.append(item)
        elif isinstance(x, dict):
            out.append(x)
    return out

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")[:50] or "plan"

def cell(v):
    if isinstance(v, (int, float)):
        return v
    s = "" if v is None else str(v)
    return "'" + s if s[:1] in "=+-@" else s

def water_md(w, updates):
    u = updates.get(w.get("id"), {})
    lines = [f"### {w.get('name','(unnamed)')}"]
    status = u.get("open", w.get("open"))
    if status: lines.append(f"- Status: {status}" + (f" (checked {u['checked']})" if u.get("checked") else ""))
    for key, label in (("season","Season"),("rules","Rules"),("emergency","Emergency rules"),("doh","DOH shellfish"),("reports","Reports"),("access","Access"),("why","Why go")):
        v = u.get(key) or w.get(key)
        if isinstance(v, list):
            v = "; ".join(
                (f"{x.get('name','')} ({x.get('lat')}, {x.get('lng')})" + (f": {x['notes']}" if x.get("notes") else "")) if isinstance(x, dict) else str(x)
                for x in v)
        if v: lines.append(f"- {label}: {v}")
    sp = w.get("species")
    if sp:
        names = [s.get("name", s) if isinstance(s, dict) else s for s in sp]
        lines.append("- Species: " + ", ".join(map(str, names)))
    if w.get("lat") is not None:
        lines.append(f"- Location: {w['lat']}, {w['lng']}")
    return "\n".join(lines)

def base_waters(repo):
    p = os.path.join(repo, "site", "waters.json")
    if not os.path.exists(p):
        return {}
    raw = json.load(open(p))
    raw = raw.get("waters", raw) if isinstance(raw, dict) else raw
    return {w.get("id"): w for w in raw if isinstance(w, dict)}

def write_plan(repo, kind, p, updates, base=None):
    import datetime
    date = str(p.get("start") or p.get("date") or p.get("researched") or datetime.date.today().isoformat())[:10]
    name = p.get("name") or kind.replace("-", " ").capitalize()
    folder = os.path.join(repo, "plans", f"{date}-{slug(name)}")
    os.makedirs(folder, exist_ok=True)
    json.dump(p, open(os.path.join(folder, "plan.json"), "w"), indent=2, ensure_ascii=False)
    md = [f"# {name}", ""]
    if p.get("start"): md.append(f"Dates: {p.get('start')} to {p.get('end','')}")
    if p.get("radius"): md.append(f"Radius: {p['radius']} min drive")
    if p.get("summary"): md += ["", str(p["summary"])]
    waters = p.get("waters") or p.get("items") or []
    base = base or {}
    waters = [{**base.get(w.get("id"), {}), **w} if isinstance(w, dict) else w for w in waters]
    if waters:
        md += ["", "## Waters", ""]
        md += [water_md(w, updates) + "\n" for w in waters if isinstance(w, dict)]
    src = p.get("sources") or []
    if src:
        md += ["## Sources", ""] + [f"- {s}" for s in src]
    open(os.path.join(folder, "plan.md"), "w").write("\n".join(md) + "\n")
    return folder

def write_log(repo, catches, favs):
    os.makedirs(os.path.join(repo, "log"), exist_ok=True)
    hdr = ["Name", "Type", "Latitude", "Longitude", "Date", "Details"]
    crow, frow = [], []
    for c in catches:
        if c.get("lat") is None: continue
        det = " / ".join(str(x) for x in [c.get("waterName"), f"{c['length']} in" if c.get("length") else "", c.get("kept"), c.get("method"), c.get("notes")] if x)
        crow.append([f"{c.get('species','')} {c.get('date','')}".strip(), "Catch", float(c["lat"]), float(c["lng"]), c.get("date", ""), det])
    for f in favs:
        if f.get("lat") is None: continue
        frow.append([f.get("name", ""), "Favorite spot", float(f["lat"]), float(f["lng"]), "", f.get("notes", "")])
    for fname, rows in (("catches.csv", crow), ("favorites.csv", frow)):
        with open(os.path.join(repo, "log", fname), "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(hdr); w.writerows([[cell(v) for v in r] for r in rows])
    pm = lambda r: (f"<Placemark><name>{html.escape(str(r[0]))}</name><description>{html.escape(str(r[5]))}</description>"
                    f"<Point><coordinates>{r[3]},{r[2]},0</coordinates></Point></Placemark>")
    kml = ('<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>PNW fishing</name>'
           f'<Folder><name>Catches</name>{"".join(map(pm, crow))}</Folder>'
           f'<Folder><name>Favorite spots</name>{"".join(map(pm, frow))}</Folder></Document></kml>\n')
    open(os.path.join(repo, "log", "pins.kml"), "w").write(kml)
    return len(crow), len(frow)

def main(dump, repo):
    updates = {u.get("id"): u for u in load(dump, "updates.json")}
    base = base_waters(repo)
    made = [write_plan(repo, "trip", t, updates, base) for t in load(dump, "trips.json")]
    made += [write_plan(repo, "day-out", d, updates, base) for d in load(dump, "dayout.json") if d.get("items")]
    nc, nf = write_log(repo, load(dump, "catches.json"), load(dump, "favs.json"))
    print(f"plans: {len(made)}  catches: {nc}  favorites: {nf}")
    for m in made: print(" ", os.path.relpath(m, repo))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
