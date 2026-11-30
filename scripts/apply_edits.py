"""Copy edits the user made on the published page back into the project folder.

The page saves edits in the artifact's database, collection "edits", one document per adventure
(id = entry id):
  {"order": ["scene-1.png", "sources/03.jpg", "asset:<id>", ...],
   "captions": {"sources/03.jpg": {"en": "...", "tr": "..."}},
   "removed": ["sources/05.webp", ...],          # pictures the owner took out
   "cover": ["scene-1.png", "scene-2.png", ...],  # 1 picture = the cover, 2 to 4 = a split cover ([] = first picture)
   "added": [{"id": "<32 hex>"}, ...],            # pictures the owner uploaded on the page
   "text": {"title": {"en","tr"}, "flavor": {...}, "situation": {...}, "story": {...},
            "date": "YYYY-MM-DD", "time": "HH:MM", "level": 32|null, "rarity": "...", "activity": "...",
            "places": ["<place.name>", "<places[0].name>", ...],
            "party": {"<member name>": {"role": "...", "mood": {"en","tr"}}}}}  # text edited on the page
Keys are scene images (scenes[].image), screenshot files (sources.screenshots[].file) and
"asset:<id>" for pictures added on the page, in one list: the page shows all pictures together.

Claude reads them with the ArtifactData tool (action "list", collection "edits"), writes them to a
JSON file as {"<entry-id>": {order, captions, removed, added}, ...}. For every added picture, Claude
first saves the uploaded file with the Artifact tool (action "read", path "<id>", out_dir <dir>), which
names it "<id>.<ext>". Then:

  py -I scripts/apply_edits.py <edits.json> [<dir with added pictures>]

This writes the cover choice to entry.json -> cover, the order to entries/<id>/entry.json -> pictures_order (and reorders sources.screenshots),
updates captions, marks removed pictures "hidden": true (files are kept; set it back to false to undo),
and copies added pictures into sources/NN.<ext> as new screenshots (their uploaded copy is reused, no
second upload). Afterwards rebuild, publish, commit, and delete the applied database documents
(ArtifactData "delete") so the page and the folder agree again.
"""
import glob, json, os, re, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import KIT, ROOT  # noqa: E402  (ROOT = your journal folder, KIT = this kit)


def next_name(folder, ext):
    nums = [int(m.group(1)) for f in os.listdir(folder) if (m := re.match(r"(\d+)\.", f))] if os.path.isdir(folder) else []
    return f"{(max(nums) if nums else 0) + 1:02d}{ext}"


def main(path, asset_dir=None):
    edits = json.load(open(path, encoding="utf-8"))
    for eid, ed in edits.items():
        p = os.path.join(ROOT, "entries", eid, "entry.json")
        if not os.path.exists(p):
            print(f"skip {eid}: no such adventure")
            continue
        d = json.load(open(p, encoding="utf-8"))
        d.setdefault("sources", {}).setdefault("screenshots", [])
        shots = d["sources"]["screenshots"]
        rename = {}
        # Added pictures: copy into sources/ and reuse the uploaded asset.
        for a in ed.get("added") or []:
            aid = a.get("id") if isinstance(a, dict) else None
            if not (isinstance(aid, str) and re.fullmatch(r"[0-9a-f]{32}", aid)):
                continue
            found = glob.glob(os.path.join(asset_dir or "", aid + ".*")) if asset_dir else []
            if not found:
                sys.exit(f"{eid}: added picture {aid} not found in {asset_dir!r}; save it first (Artifact read path={aid})")
            src_dir = os.path.join(ROOT, "entries", eid, "sources")
            os.makedirs(src_dir, exist_ok=True)
            name = next_name(src_dir, os.path.splitext(found[0])[1].lower())
            shutil.copyfile(found[0], os.path.join(src_dir, name))
            key = "sources/" + name
            shots.append({"file": key, "added_on_page": True})
            d.setdefault("published", {})[key] = "/_blob/" + aid
            rename["asset:" + aid] = key
            print(f"{eid}: added {key}")
        order_in = [rename.get(k, k) for k in ed.get("order") or [] if isinstance(k, str)]
        caps_in = {rename.get(k, k): v for k, v in (ed.get("captions") or {}).items()}
        by = {s["file"]: s for s in shots}
        scenes = {sc["image"]: sc for sc in d.get("scenes", []) if sc.get("image")}
        allp = {**scenes, **by}
        for k in ed.get("removed") or []:
            if k in allp:
                allp[k]["hidden"] = True
                print(f"{eid}: removed {k}")
        if order_in:
            order = [k for k in order_in if k in allp and not allp[k].get("hidden")]
            d["pictures_order"] = order
            out = [by[f] for f in order if f in by]
            out += [s for s in shots if s not in out]
            d["sources"]["screenshots"] = out
        if isinstance(ed.get("cover"), list):
            cover = [k for k in (rename.get(k, k) for k in ed["cover"] if isinstance(k, str)) if k in allp and not allp[k].get("hidden")][:4]
            if cover != (d.get("cover") or []):
                if cover:
                    d["cover"] = cover
                else:
                    d.pop("cover", None)
                print(f"{eid}: cover -> {cover or 'first picture'}")
        n = 0
        for f, cap in caps_in.items():
            if f in allp and isinstance(cap, dict):
                c = allp[f].setdefault("caption", {})
                for lang in ("en", "tr"):
                    if isinstance(cap.get(lang), str) and cap[lang] != c.get(lang, ""):
                        c[lang] = cap[lang]; n += 1
                if not any(c.values()):
                    allp[f].pop("caption", None)   # no caption: leave the picture without one
        changes = apply_text(d, ed.get("text"))
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(d, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        print(f"{eid}: order applied, {n} caption change(s)")
        for c in changes:
            print(f"{eid}: {c}")


def apply_text(d, x):
    """Text edits made on the page (same rules as applyText in site/index.html). Returns what changed."""
    out = []
    if not isinstance(x, dict):
        return out

    def bi(v):
        return {k: v[k] for k in ("en", "tr") if isinstance(v, dict) and isinstance(v.get(k), str)}

    for k in ("title", "flavor", "situation", "story"):
        v = bi(x.get(k))
        for lang, s in v.items():
            cur = d[k] if isinstance(d.get(k), dict) else d.setdefault(k, {}) if k not in d else None
            if isinstance(cur, dict) and cur.get(lang, "") != s:
                cur[lang] = s
                out.append(f"{k}.{lang} changed")
    if isinstance(x.get("date"), str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", x["date"]) and x["date"] != d.get("date"):
        d["date"] = x["date"]; out.append(f"date -> {x['date']}")
    if isinstance(x.get("time"), str) and x["time"] != (d.get("time") or ""):
        d["time"] = x["time"]; out.append(f"time -> {x['time']}")
    lv = x.get("level", "missing")
    if (lv is None or (isinstance(lv, int) and 0 < lv <= 60)) and lv != d.get("level"):
        d["level"] = lv; out.append(f"level -> {lv}")
    if x.get("rarity") in ("common", "rare", "epic", "legendary") and x["rarity"] != d.get("rarity"):
        d["rarity"] = x["rarity"]; out.append(f"rarity -> {x['rarity']}")
    acts = ("dungeon", "raid", "battleground", "quest", "world-pvp", "rp", "exploration", "milestone", "profession", "social")
    if x.get("activity") in acts and x["activity"] != d.get("activity"):
        d["activity"] = x["activity"]; out.append(f"activity -> {x['activity']}")
    places = [d.get("place")] + list(d.get("places") or [])
    for i, name in enumerate(x.get("places") or []):
        if isinstance(name, str) and name.strip() and i < len(places) and isinstance(places[i], dict) and places[i].get("name") != name.strip():
            out.append(f"place {places[i].get('name')!r} -> {name.strip()!r}")
            places[i]["name"] = name.strip()
    party = x.get("party") if isinstance(x.get("party"), dict) else {}
    for m in d.get("party") or []:
        q = party.get(m.get("name"))
        if not isinstance(q, dict):
            continue
        if isinstance(q.get("role"), str) and q["role"] != (m.get("role") or ""):
            if q["role"]:
                m["role"] = q["role"]
            else:
                m.pop("role", None)
            out.append(f"{m['name']}: role changed")
        mood = bi(q.get("mood"))
        if any(mood.get(k) != (m.get("mood") or {}).get(k, "") for k in mood):
            new = {**(m.get("mood") or {}), **mood}
            if any(new.values()):
                m["mood"] = new
            else:
                m.pop("mood", None)
            out.append(f"{m['name']}: note changed")
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    main(*sys.argv[1:])
