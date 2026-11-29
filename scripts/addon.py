"""The Adventure Chronicle add-on: the kit's copy (addon/AdventureChronicle) is the only one ever edited;
the copy in the game's AddOns folder is an install of it.

  py -I scripts/addon.py status    # is the game's copy the same as the kit's? (read-only)
  py -I scripts/addon.py install   # copy the kit's add-on into <wow_dir>/Interface/AddOns/AdventureChronicle

Install writes only inside Interface/AddOns/AdventureChronicle (our own add-on). The game picks up a new
add-on folder after a restart of the game, changed files after /reload.
"""
import hashlib, json, os, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ADDON, KIT, OLD_ADDON  # noqa: E402
import wowdata  # noqa: E402

SRC = os.path.join(KIT, "addon", ADDON)


def files(folder):
    out = {}
    if os.path.isdir(folder):
        for n in sorted(os.listdir(folder)):
            p = os.path.join(folder, n)
            if os.path.isfile(p):
                with open(p, "rb") as f:
                    out[n] = hashlib.sha256(f.read()).hexdigest()
    return out


def target():
    cfg = wowdata.config()
    if not cfg or not os.path.isdir(cfg.get("wow_dir", "")):
        sys.exit("WoW folder not found on this machine (journal/config/local.json)")
    return os.path.join(cfg["wow_dir"], "Interface", "AddOns")


def status():
    addons = target()
    dst = os.path.join(addons, ADDON)
    a, b = files(SRC), files(dst)
    state = "not installed" if not b else ("same" if a == b else "different")
    print(json.dumps({"addon": ADDON, "installed": state,
                      "differs": sorted(n for n in set(a) | set(b) if a.get(n) != b.get(n)) if b else [],
                      "old_name_folder": os.path.isdir(os.path.join(addons, OLD_ADDON))}, indent=2))


def install():
    addons = target()
    if not os.path.isdir(addons):
        sys.exit("no Interface/AddOns folder in the WoW folder: start the game once, then try again")
    old = os.path.join(addons, OLD_ADDON)
    if os.path.exists(os.path.join(old, OLD_ADDON + ".lua")) and os.path.getsize(os.path.join(old, OLD_ADDON + ".lua")) > 1000:
        sys.exit(f"the full old add-on ({OLD_ADDON}) is still installed; both would record everything twice. "
                 "Replace it with the small stub first (it only keeps the old records loadable), then install.")
    dst = os.path.join(addons, ADDON)
    os.makedirs(dst, exist_ok=True)
    for n in files(SRC):
        shutil.copy2(os.path.join(SRC, n), os.path.join(dst, n))
    print(json.dumps({"installed": dst, "files": sorted(files(SRC)),
                      "same": files(SRC) == files(dst)}, indent=2))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"status": status, "install": install}.get(cmd, lambda: sys.exit(__doc__))()
