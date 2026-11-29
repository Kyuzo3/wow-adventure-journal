"""Official Armory picture of a WoW Forever character, as the look reference for paintings.

  py -I scripts/armory.py url "First Last"            # the character's Armory page
  py -I scripts/armory.py ref <companion-slug> ["First Last"]
        # save the whole-body picture, trimmed, to <TEMP>/AdventureJournal/armory/<slug>.png
        # (name defaults to the companion's trp3_key). Only for making a picture: never kept in the journal.
  py -I scripts/armory.py clean    # delete those temporary pictures (once the pictures are done)

Reads only Blizzard's public pages (worldofwarcraft.blizzard.com, render.worldofwarcraft.com).
Region: journal/config/journal.json -> armory_region.
"""
import json, os, re, shutil, subprocess, sys, tempfile, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ROOT  # noqa: E402

TMP = os.path.join(tempfile.gettempdir(), "AdventureJournal", "armory")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AdventureJournal/1.0"}


def region():
    cfg = json.load(open(os.path.join(ROOT, "config", "journal.json"), encoding="utf-8"))
    r = cfg.get("armory_region")
    if not r:
        sys.exit("no armory_region in journal/config/journal.json")
    return r


def page_url(name):
    slug = "-".join(urllib.parse.quote(p) for p in name.strip().lower().split())
    return f"https://worldofwarcraft.blizzard.com/en-gb/forever/{region()}/armory/character/{slug}"


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read()


def ref(slug, name=None):
    cp = os.path.join(ROOT, "companions", slug + ".json")
    comp = json.load(open(cp, encoding="utf-8")) if os.path.exists(cp) else None
    name = name or (comp or {}).get("trp3_key")
    if not name:
        sys.exit("give the in-game name: armory.py ref <slug> \"First Last\"")
    url = page_url(name)
    try:
        html = get(url).decode("utf-8", "replace")
    except Exception as e:
        sys.exit(json.dumps({"name": name, "armory": url, "error": f"page not found ({e})"}))
    m = re.search(r"https://render\.worldofwarcraft\.com/forever-[a-z]+/character/[^\"'\\) ]+-main-raw\.png", html)
    if not m:
        sys.exit(json.dumps({"name": name, "armory": url, "error": "no character picture on the page"}))
    out = os.path.join(TMP, slug + ".png")
    os.makedirs(TMP, exist_ok=True)
    with open(out, "wb") as f:
        f.write(get(m.group(0)))
    try:  # cut the empty space around the character (Windows)
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        os.path.join(os.path.dirname(os.path.abspath(__file__)), "capture", "trim.ps1"), "-In", out, "-Out", out],
                       check=True, capture_output=True)
    except Exception:
        pass
    print(json.dumps({"name": name, "armory": url, "saved": out.replace("\\", "/")}, indent=2))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["url"] and len(a) == 2:
        print(page_url(a[1]))
    elif a[:1] == ["clean"]:
        shutil.rmtree(TMP, ignore_errors=True)
        print(json.dumps({"deleted": TMP.replace("\\", "/")}))
    elif a[:1] == ["ref"] and len(a) in (2, 3):
        ref(a[1], a[2] if len(a) == 3 else None)
    else:
        sys.exit(__doc__)
