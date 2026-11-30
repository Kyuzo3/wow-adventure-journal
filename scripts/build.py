"""Build site/data/journal.json from the folder, and track which images still need uploading.

  py -I scripts/build.py                 # make web copies, report images to upload, write journal.json
  py -I scripts/build.py record <owner> <key> <url>
        # save an uploaded asset URL. <owner> is an entry id, "character:<slug>" or "companion:<slug>";
        # <key> is the local relative image path (e.g. scene.jpg, sources/01.png, sheet.png)
  py -I scripts/build.py reset-published # forget all asset URLs (moving to a new artifact)

Images are published as web-sized JPEG copies (<folder>/web/<name>.jpg, gitignored, regenerated).

Drafts: an entry with "draft": true (an adventure still being played) is left out of the build, its
pictures are never listed for upload, so no publish can carry it. Only the local test page
(scripts/site.py preview) shows drafts, marked "Draft".
"""
import glob, json, os, shutil, subprocess, sys, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import KIT, ROOT  # noqa: E402  (ROOT = your journal folder, KIT = this kit)
OUT = os.path.join(KIT, "site", "data", "journal.json")
PUBLISH_FIELDS_DROP = {"published", "art", "look"}  # look = prompt text, not for the page
INCLUDE_DRAFTS = False  # True only for the local test page (site.py preview)


def rd(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def wr(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
        f.write("\n")


def web_copy(folder, rel):
    src = os.path.join(folder, rel)
    if not os.path.exists(src):
        return None
    out = os.path.join(folder, "web", os.path.splitext(rel.replace("/", "_"))[0] + ".jpg")
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(src):
        if sys.platform == "win32":
            subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                            os.path.join(KIT, "scripts", "webimg.ps1"), "-In", src, "-Out", out, "-Max", "2560", "-Quality", "93"],
                           check=True, capture_output=True)
        else:
            os.makedirs(os.path.dirname(out), exist_ok=True)
            shutil.copyfile(src, out)
    return out


def art_image(d):
    art = d.get("art") or {}
    return art.get("image") or art.get("card")  # "card" is the old name


def scene_images(d):
    """Images made for an entry: scenes[].image, or the single art.image of older entries."""
    if d.get("scenes"):
        return [sc["image"] for sc in d["scenes"] if sc.get("image") and not sc.get("hidden")]
    one = art_image(d)
    return [one] if one else []


def owners():
    """Yield (owner_id, folder, json_path, data, image_keys)."""
    for p in sorted(glob.glob(os.path.join(ROOT, "characters", "*", "character.json"))):
        d = rd(p); keys = [d[k] for k in ("sheet", "portrait") if d.get(k)]  # portrait = face for the round badge
        yield "character:" + d["slug"], os.path.dirname(p), p, d, keys
    for p in sorted(glob.glob(os.path.join(ROOT, "companions", "*.json"))):
        d = rd(p); keys = [d["sheet"]] if d.get("sheet") else []
        yield "companion:" + d["slug"], os.path.dirname(p), p, d, keys
    for p in sorted(glob.glob(os.path.join(ROOT, "entries", "*", "entry.json"))):
        d = rd(p)
        if d.get("draft") and not INCLUDE_DRAFTS:
            continue  # unfinished adventure: never built, never uploaded, never published
        keys = [s["file"] for s in d.get("sources", {}).get("screenshots", []) if not s.get("hidden")]
        imgs = [x for x in scene_images(d) if os.path.exists(os.path.join(os.path.dirname(p), x))]
        keys = imgs + keys
        yield d["id"], os.path.dirname(p), p, d, keys


def pvp_for_page(store):
    """data/worldpvp.json as the page reads it: characters, each fight screenshot with its asset URL
    (screenshots not uploaded yet are left out)."""
    pub = store.get("published", {})
    chars = store.get("characters", {})
    for c in chars.values():
        for enc in c.get("encounters", []):
            shots = [{**s, "url": pub[s["file"]]} for s in enc.get("shots") or [] if s.get("file") in pub]
            if shots:
                enc["shots"] = shots
            else:
                enc.pop("shots", None)
    return chars


def build():
    pending, chars, comps, entries = [], [], {}, []
    for oid, folder, path, d, keys in owners():
        pub = d.get("published", {})
        for k in keys:
            wc = web_copy(folder, k)
            if wc and k not in pub:
                pending.append({"owner": oid, "key": k, "upload": os.path.relpath(wc, KIT).replace("\\", "/")})
        img = {k: pub[k] for k in keys if k in pub}
        if oid.startswith("character:"):
            ch = {**{k: v for k, v in d.items() if k not in PUBLISH_FIELDS_DROP}, "sheet_url": img.get(d.get("sheet")), "portrait_url": img.get(d.get("portrait"))}
            if isinstance(ch.get("profile"), dict):  # out-of-character notes are not part of the journal
                ch["profile"] = {k: v for k, v in ch["profile"].items() if k != "ooc"}
            chars.append(ch)
        elif oid.startswith("companion:"):
            c = {**{k: v for k, v in d.items() if k not in PUBLISH_FIELDS_DROP}, "sheet_url": img.get(d.get("sheet"))}
            if isinstance(c.get("profile"), dict):  # out-of-character notes are not part of the journal
                c["profile"] = {k: v for k, v in c["profile"].items() if k != "ooc"}
            comps[d["slug"]] = c
        elif not d.get("hidden"):
            e = {k: v for k, v in d.items() if k not in PUBLISH_FIELDS_DROP}
            # Pictures the owner removed on the page are kept in the folder but not published.
            if e.get("sources", {}).get("screenshots"):
                e["sources"] = {**e["sources"], "screenshots": [s for s in e["sources"]["screenshots"] if not s.get("hidden")]}
            for s in e.get("sources", {}).get("screenshots", []):
                s["url"] = img.get(s["file"])
            scenes = [sc for sc in d.get("scenes") or [] if not sc.get("hidden")] or ([{"image": art_image(d)}] if art_image(d) else [])
            e["scenes"] = [{"url": img.get(sc.get("image")), "file": sc.get("image"), "caption": sc.get("caption"), "place": sc.get("place"),
                            "sources": [img.get(f) for f in sc.get("sources", []) if img.get(f)],
                            "temporary": bool(sc.get("redo") or (d.get("art") or {}).get("redo"))}
                           for sc in scenes]
            e["scenes"] = [sc for sc in e["scenes"] if sc["url"]]
            e["image_url"] = e["scenes"][0]["url"] if e["scenes"] else None
            if not e["image_url"]:  # no illustration yet: use the first screenshot
                shots = [s for s in e.get("sources", {}).get("screenshots", []) if s.get("url")]
                e["image_url"] = shots[0]["url"] if shots else None
                e["image_is_screenshot"] = True
            entries.append(e)
    def night_time(t):  # a play night runs past midnight: 02:07 on the 27th comes after 22:00 on the 27th
        return ("%02d" % (int(t[:2]) + 24) + t[2:]) if t and t[:2].isdigit() and int(t[:2]) < 6 else (t or "")
    entries.sort(key=lambda e: (e.get("date", ""), night_time(e.get("time", ""))))
    # A companion lists only adventures that are on the page: never a draft's or hidden entry's id.
    built = {e.get("id") for e in entries}
    for c in comps.values():
        if isinstance(c.get("entries"), list):
            c["entries"] = [x for x in c["entries"] if x in built]
    zones =rd(os.path.join(KIT, "data", "zones.json"))
    cfg = rd(os.path.join(ROOT, "config", "journal.json"))
    pvp_path = os.path.join(ROOT, "data", "worldpvp.json")  # made by scripts/pvplog.py
    pvp = pvp_for_page(rd(pvp_path)) if os.path.exists(pvp_path) else {}
    # Consistency: a character is never shown below a level the journal itself records for them
    # (an adventure's level, a World PvP fight's level). The add-on's level goes into character.json
    # through scripts/pvplog.py; this catches anything older.
    for ch in chars:
        seen = [ch.get("level") or 0]
        for e in entries:
            if e.get("character") == ch.get("slug"):
                seen += [x for x in (e.get("level"), e.get("level_end")) if isinstance(x, int)]
        seen += [x.get("my_level") for x in (pvp.get(ch.get("slug")) or {}).get("encounters", []) if isinstance(x.get("my_level"), int)]
        if max(seen) > (ch.get("level") or 0):
            print(f"note: {ch.get('slug')} level {ch.get('level')} -> {max(seen)} (from the journal's own records)", file=sys.stderr)
            ch["level"] = max(seen)
    wr(OUT, {"generated": datetime.datetime.now().isoformat(timespec="minutes"),
             "title": cfg.get("title", "Adventure Journal"), "armory_region": cfg.get("armory_region"), "author": cfg.get("author"), "characters": chars, "companions": comps,
             "entries": entries, "zones": zones, "worldpvp": pvp})
    print(json.dumps({"written": os.path.relpath(OUT, KIT), "entries": len(entries),
                      "characters": len(chars), "companions": len(comps), "to_upload": pending}, indent=2, ensure_ascii=False))


def record(owner, key, url):
    # Git Bash rewrites "/_blob/..." into "C:/Program Files/Git/_blob/..."; keep only the real part.
    if "/_blob/" in url and not url.startswith("https://"):
        url = url[url.index("/_blob/"):]
    if not (url.startswith("/_blob/") or url.startswith("https://")):
        sys.exit(f"not an asset URL: {url}")
    for oid, folder, path, d, keys in owners():
        if oid == owner:
            d.setdefault("published", {})[key] = url
            wr(path, d)
            print(f"recorded {owner} {key}")
            return
    sys.exit(f"unknown owner {owner}")


def reset():
    for oid, folder, path, d, keys in owners():
        if d.get("published"):
            d["published"] = {}
            wr(path, d)
    print("all asset URLs cleared")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if not a:
        build()
    elif a[0] == "record" and len(a) == 4:
        record(*a[1:])
    elif a[0] == "reset-published":
        reset()
    else:
        sys.exit(__doc__)
