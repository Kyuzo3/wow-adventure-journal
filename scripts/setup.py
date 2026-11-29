"""First-time setup of a new journal (used by the `kur` / setup skill). Python standard library only.

  py -I scripts/setup.py check                 # what is ready: Python, git, journal folder, WoW, add-on
  py -I scripts/setup.py find-wow              # WoW Forever folders on this PC and the accounts in each
  py -I scripts/setup.py create --wow "<dir>" --account "<ACCOUNT>" --lang tr --name "<Character>"
                                               # make journal/ from template/journal (never overwrites)

`create` refuses to run when journal/ already holds a journal. It writes only inside journal/.
"""
import argparse, json, os, shutil, string, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ADDON, KIT, ROOT  # noqa: E402

TEMPLATE = os.path.join(KIT, "template", "journal")


def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return (r.stdout or r.stderr).strip().splitlines()[0] if r.returncode == 0 else None
    except Exception:
        return None


def registry_wow():
    """Install folders Battle.net wrote in the registry (read-only)."""
    out = []
    try:
        import winreg
        for hive, key in [(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Blizzard Entertainment\World of Warcraft"),
                          (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Blizzard Entertainment\World of Warcraft")]:
            try:
                with winreg.OpenKey(hive, key) as k:
                    v = winreg.QueryValueEx(k, "InstallPath")[0]
                    out.append(os.path.dirname(os.path.normpath(v)))  # InstallPath points into a flavor folder
            except OSError:
                pass
    except ImportError:
        pass
    return out


def find_wow():
    roots = registry_wow()
    for d in string.ascii_uppercase:
        drive = d + ":\\"
        if not os.path.exists(drive):
            continue
        for sub in ["World of Warcraft", r"Program Files (x86)\World of Warcraft", r"Program Files\World of Warcraft",
                    r"Games\World of Warcraft", r"Blizzard\World of Warcraft", r"Battle.net\World of Warcraft"]:
            roots.append(os.path.join(drive, sub))
    found, seen = [], set()
    for r in roots:
        if not os.path.isdir(r):
            continue
        for flavor in sorted(os.listdir(r)):
            p = os.path.join(r, flavor)
            key = os.path.normcase(os.path.abspath(p))
            if key in seen or not (flavor.startswith("_") and flavor.endswith("_")) or not os.path.isdir(p):
                continue
            seen.add(key)
            acc_dir = os.path.join(p, "WTF", "Account")
            accounts = sorted(a for a in os.listdir(acc_dir) if os.path.isdir(os.path.join(acc_dir, a))
                              and a != "SavedVariables") if os.path.isdir(acc_dir) else []
            found.append({"wow_dir": p.replace("\\", "/"), "flavor": flavor, "accounts": accounts,
                          "forever": "forever" in flavor.lower(), "has_addons_folder": os.path.isdir(os.path.join(p, "Interface", "AddOns"))})
    found.sort(key=lambda f: not f["forever"])
    return found


def is_journal():
    return os.path.exists(os.path.join(ROOT, "JOURNAL.md"))


def check():
    local = os.path.join(ROOT, "config", "local.json")
    cfg = json.load(open(local, encoding="utf-8")) if os.path.exists(local) else None
    addon = None
    if cfg and os.path.isdir(cfg.get("wow_dir", "")):
        addon = "installed" if os.path.isdir(os.path.join(cfg["wow_dir"], "Interface", "AddOns", ADDON)) else "not installed"
    print(json.dumps({
        "python": sys.version.split()[0],
        "git": run(["git", "--version"]),
        "kit_is_git_clone": os.path.isdir(os.path.join(KIT, ".git")),
        "journal": ROOT.replace("\\", "/"), "journal_exists": is_journal(),
        "journal_has_history": os.path.isdir(os.path.join(ROOT, ".git")),
        "wow_config": bool(cfg), "addon": addon,
    }, indent=2))


def create(a):
    if is_journal():
        sys.exit("journal/ already holds a journal; nothing changed")
    if not os.path.isdir(os.path.join(a.wow, "WTF", "Account", a.account)):
        sys.exit(f"no WTF/Account/{a.account} in {a.wow}; log in to the game once, then try again")
    for dirpath, _, names in os.walk(TEMPLATE):
        rel = os.path.relpath(dirpath, TEMPLATE)
        dst_dir = os.path.normpath(os.path.join(ROOT, rel))
        os.makedirs(dst_dir, exist_ok=True)
        for n in names:
            dst = os.path.join(dst_dir, n)
            if not os.path.exists(dst):
                shutil.copy2(os.path.join(dirpath, n), dst)
    # The game's region (WTF/Config.wtf: SET portal "EU") gives the Armory links on the page.
    try:
        import re
        txt = open(os.path.join(a.wow, "WTF", "Config.wtf"), encoding="utf-8", errors="replace").read()
        m = re.search(r'SET portal "(\w+)"', txt)
        if m:
            jc = os.path.join(ROOT, "config", "journal.json")
            d = json.load(open(jc, encoding="utf-8"))
            d["armory_region"] = m.group(1).lower()
            json.dump(d, open(jc, "w", encoding="utf-8"), indent=2)
    except OSError:
        pass
    with open(os.path.join(ROOT, "config", "local.json"), "w", encoding="utf-8") as f:
        json.dump({"wow_dir": a.wow.replace("\\", "/"), "account": a.account}, f, indent=2)
    if a.name:  # a first, mostly empty character page; Claude fills race, class, level and profile from the game data
        slug = "".join(ch for ch in a.name.lower() if ch.isalnum()) or "me"
        cdir = os.path.join(ROOT, "characters", slug)
        os.makedirs(cdir, exist_ok=True)
        cp = os.path.join(cdir, "character.json")
        if not os.path.exists(cp):
            with open(cp, "w", encoding="utf-8") as f:
                json.dump({"slug": slug, "name": a.name, "full_name": None, "trp3_key": None, "race": None, "class": None,
                           "faction": None, "ruleset": None, "level": None, "color": "#C9A227", "home": None,
                           "look": None, "tagline": None, "sheet": None, "guild": None, "profile": None},
                          f, indent=2, ensure_ascii=False)
    jm = os.path.join(ROOT, "JOURNAL.md")
    s = open(jm, encoding="utf-8").read().replace("{{LANG}}", a.lang).replace("{{NAME}}", a.name)
    open(jm, "w", encoding="utf-8").write(s)
    made = {"journal": ROOT.replace("\\", "/"), "git": None}
    if run(["git", "--version"]):
        subprocess.run(["git", "-C", ROOT, "init", "-q"], check=True)
        subprocess.run(["git", "-C", ROOT, "add", "-A"], check=True)
        subprocess.run(["git", "-C", ROOT, "-c", "user.name=Adventure Journal", "-c", "user.email=journal@localhost",
                        "commit", "-q", "-m", "New journal"], check=True)
        subprocess.run(["git", "-C", ROOT, "config", "user.name", "Adventure Journal"], check=True)
        subprocess.run(["git", "-C", ROOT, "config", "user.email", "journal@localhost"], check=True)
        made["git"] = "history started"
    print(json.dumps(made, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("check")
    sub.add_parser("find-wow")
    c = sub.add_parser("create")
    c.add_argument("--wow", required=True)
    c.add_argument("--account", required=True)
    c.add_argument("--lang", default="en")
    c.add_argument("--name", default="")
    a = p.parse_args()
    if a.cmd == "check":
        check()
    elif a.cmd == "find-wow":
        print(json.dumps(find_wow(), indent=2))
    elif a.cmd == "create":
        create(a)
    else:
        sys.exit(__doc__)
