"""The Adventure Journal Chronicle add-on: the kit's copy (addon/AdventureJournalChronicle) is the only one ever edited;
the copy in the game's AddOns folder is an install of it.

  py -I scripts/addon.py status    # is the game's copy the same as the kit's? (read-only)
  py -I scripts/addon.py install   # copy the kit's add-on into <wow_dir>/Interface/AddOns/AdventureJournalChronicle
  py -I scripts/addon.py backup    # copy the add-on's saved records into journal/addon-data/ (WoW is only read)
  py -I scripts/addon.py restore --yes   # put that copy back into the game (only with the user's yes, game closed)

Install writes only inside Interface/AddOns/AdventureJournalChronicle (our own add-on). The game picks up a new
add-on folder after a restart of the game, changed files after /reload.
"""
import hashlib, json, os, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ADDON, KIT, OLD_ADDONS, ROOT  # noqa: E402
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
                      "old_name_folders": [n for n, _ in OLD_ADDONS if os.path.isdir(os.path.join(addons, n))]}, indent=2))


def install():
    addons = target()
    if not os.path.isdir(addons):
        sys.exit("no Interface/AddOns folder in the WoW folder: start the game once, then try again")
    for name, _ in OLD_ADDONS:
        lua = os.path.join(addons, name, name + ".lua")
        if os.path.exists(lua) and os.path.getsize(lua) > 1000:
            sys.exit(f"the full old add-on ({name}) is still installed; both would record everything twice. "
                     "Replace it with the small stub first (it only keeps the old records loadable), then install.")
    dst = os.path.join(addons, ADDON)
    os.makedirs(dst, exist_ok=True)
    for n in files(SRC):
        shutil.copy2(os.path.join(SRC, n), os.path.join(dst, n))
    print(json.dumps({"installed": dst, "files": sorted(files(SRC)),
                      "same": files(SRC) == files(dst)}, indent=2))


BACKUP = os.path.join(ROOT, "addon-data")


def saved_files():
    cfg = wowdata.config()
    if not cfg or not os.path.isdir(cfg.get("wow_dir", "")):
        sys.exit("WoW folder not found on this machine (journal/config/local.json)")
    d = wowdata.sv_dir(cfg)
    return d, [n + ".lua" for n in [ADDON] + [o for o, _ in OLD_ADDONS]]


def backup():
    """The add-on's raw records (everyone met, every event, PvP scores) live only in the game's folder;
    keep a copy in the journal so git and the journal's backups hold it too."""
    d, names = saved_files()
    os.makedirs(BACKUP, exist_ok=True)
    out = {}
    for n in names:
        src, dst = os.path.join(d, n), os.path.join(BACKUP, n)
        if not os.path.exists(src):
            continue
        if os.path.exists(dst) and files(BACKUP).get(n) == hashlib.sha256(open(src, "rb").read()).hexdigest():
            out[n] = "unchanged"
            continue
        if os.path.exists(dst) and os.path.getsize(src) < os.path.getsize(dst) * 0.5:
            out[n] = "NOT copied: the game's file is less than half the size of the copy (lost records?); ask the user"
            continue
        shutil.copy2(src, dst)
        out[n] = "copied"
    print(json.dumps({"backup": BACKUP.replace("\\", "/"), "files": out}, indent=2))


def restore():
    if "--yes" not in sys.argv:
        sys.exit("restore writes into the game's folder: only with the user's yes, game closed (add --yes)")
    d, names = saved_files()
    os.makedirs(d, exist_ok=True)
    done = []
    for n in names:
        src, dst = os.path.join(BACKUP, n), os.path.join(d, n)
        if os.path.exists(src) and not os.path.exists(dst):
            shutil.copy2(src, dst)
            done.append(n)
    print(json.dumps({"restored": done, "note": "existing game files are never overwritten"}, indent=2))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"status": status, "install": install, "backup": backup, "restore": restore}.get(cmd, lambda: sys.exit(__doc__))()
