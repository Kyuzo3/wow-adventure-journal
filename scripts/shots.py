"""The user's WoW screenshots inbox: find new ones, group them by time, make contact sheets, track them.

  py -I scripts/shots.py new [--gap 30]        # screenshots not handled yet, grouped into play sessions
  py -I scripts/shots.py sheet <group-no> [--gap 30]   # contact sheet PNG of one group (for Claude/user to look at)
  py -I scripts/shots.py import <entry-id> <file> [<file> ...]   # copy into entries/<id>/sources/, mark used
  py -I scripts/shots.py skip <file> [<file> ...] [--why "..."]  # mark as not part of any moment
  py -I scripts/shots.py list                  # everything already handled
  py -I scripts/shots.py tidy [--dry]          # delete WoW-folder originals the journal holds an identical copy of

Screenshots are read from <wow_dir>/Screenshots (config/local.json) or, when the user drops files there,
from inbox/. Names look like WoWScrnShot_MMDDYY_HHMMSS.jpg (local time); the name gives the time.
The WoW folder is only read, except "tidy": a screenshot the journal uses lives in one place, the
journal (user, 2026-11-29), so its WoW original is deleted once an identical copy is in the journal.
State lives in data/screenshots.json (committed).
"""
import argparse, datetime, json, os, re, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import KIT, ROOT  # noqa: E402  (ROOT = your journal folder, KIT = this kit)
STATE = os.path.join(ROOT, "data", "screenshots.json")
NAME = re.compile(r"WoWScrnShot_(\d{2})(\d{2})(\d{2})_(\d{2})(\d{2})(\d{2})", re.I)
EXT = (".jpg", ".jpeg", ".png", ".tga", ".webp")


def folders():
    out = []
    cfg = os.path.join(ROOT, "config", "local.json")
    if os.path.exists(cfg):
        wow = json.load(open(cfg, encoding="utf-8")).get("wow_dir")
        if wow and os.path.isdir(os.path.join(wow, "Screenshots")):
            out.append(os.path.join(wow, "Screenshots"))
    out.append(os.path.join(ROOT, "inbox"))
    return out


def shot_time(path):
    m = NAME.search(os.path.basename(path))
    if m:
        mo, d, y, H, M, S = map(int, m.groups())
        return datetime.datetime(2000 + y, mo, d, H, M, S)
    return datetime.datetime.fromtimestamp(os.path.getmtime(path))


def state():
    return json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}


def save(st):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(st.items())), f, ensure_ascii=False, indent=2)
        f.write("\n")


def all_shots():
    seen = {}
    for d in folders():
        if not os.path.isdir(d):
            continue
        for n in os.listdir(d):
            p = os.path.join(d, n)
            if os.path.isfile(p) and n.lower().endswith(EXT) and n not in seen:
                seen[n] = p
    return sorted(seen.values(), key=shot_time)


def world_pvp_new():
    """New screenshots the add-on took at open-world kills and deaths (World PvP log, not adventures)."""
    st, shots = state(), addon_shots()
    return [p for p in all_shots() if os.path.basename(p) not in st
            and who_took(os.path.basename(p), shots).get("world_pvp")]


def groups(gap_min):
    st = state()
    skip = {os.path.basename(p) for p in world_pvp_new()}
    new = [p for p in all_shots() if os.path.basename(p) not in st and os.path.basename(p) not in skip]
    out, cur = [], []
    for p in new:
        if cur and (shot_time(p) - shot_time(cur[-1])).total_seconds() > gap_min * 60:
            out.append(cur); cur = []
        cur.append(p)
    if cur:
        out.append(cur)
    return out


# Why a screenshot was taken. The game names every file WoWScrnShot_<date>_<time> and add-ons can't
# choose the name, so the Adventure Journal Chronicle add-on logs each picture it takes ("shot" records with a
# reason); a file with no such reason is one the user took by hand.
LABEL = {"killing_blow": "kill", "honor_kill": "honor-kill", "pvp_death": "death", "boss_kill": "boss",
         "bg_end": "bg-end", "duel_end": "duel", "epic_loot": "loot"}
WORLD_PVP = {"killing_blow", "honor_kill", "pvp_death"}   # open-world ones belong to the World PvP log (pvplog.py)


def addon_shots():
    """{file name: shot record} for every picture Adventure Journal Chronicle took, matched by time (within 2 s)."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("wowdata", os.path.join(KIT, "scripts", "wowdata.py"))
        w = importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
        cfg = w.config()
        sv = w.chronicle_db(cfg)[1]
    except Exception:
        return {}
    out = {}
    for c in (sv.get("chars") or {}).values():
        for e in c.get("events") or []:
            if e.get("k") == "shot" and e.get("t"):
                for dt in (0, 1, -1, 2, -2):
                    n = "WoWScrnShot_" + datetime.datetime.fromtimestamp(e["t"] + dt).strftime("%m%d%y_%H%M%S") + ".jpg"
                    out.setdefault(n, e)
    return out


def who_took(name, shots):
    e = shots.get(name)
    if not e or not e.get("reason"):
        return {"by": "you"}
    target = (e.get("target") or {}).get("n") or e.get("target_npc")
    return {"by": "addon", "why": LABEL.get(e["reason"], e["reason"]), "target": target,
            "world_pvp": e["reason"] in WORLD_PVP and not e.get("inst")}


def cmd_new(a):
    gs, shots = groups(a.gap), addon_shots()
    res, pvp = [], [os.path.basename(p) for p in world_pvp_new()]
    for i, g in enumerate(gs, 1):
        files = [{"file": os.path.basename(p), "time": shot_time(p).strftime("%Y-%m-%d %H:%M:%S"), "path": p,
                  **{k: v for k, v in who_took(os.path.basename(p), shots).items() if k != "world_pvp"}} for p in g]
        res.append({"group": i, "from": files[0]["time"][:16], "to": files[-1]["time"][:16], "count": len(files), "files": files})
    print(json.dumps({"folders": folders(), "gap_minutes": a.gap, "new_groups": res,
                      "world_pvp_auto": {"count": len(pvp), "note": "taken by the add-on at open-world kills/deaths: "
                                         "they go to the World PvP tab (scripts/pvplog.py), not to adventures",
                                         "files": pvp}}, ensure_ascii=False, indent=2))


def cmd_sheet(a):
    gs = groups(a.gap)
    if not 1 <= a.group <= len(gs):
        sys.exit(f"no group {a.group} (there are {len(gs)})")
    g = gs[a.group - 1]
    out = os.path.join(tempfile.gettempdir(), f"wj_sheet_{a.group}.png")
    lst = os.path.join(tempfile.gettempdir(), f"wj_sheet_{a.group}.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for i, p in enumerate(g, 1):
            f.write(f"{p}|{i}. {shot_time(p).strftime('%d.%m %H:%M')}  {os.path.basename(p)}\n")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                    os.path.join(KIT, "scripts", "sheet.ps1"), "-List", lst, "-Out", out], check=True)
    print(out)


def cmd_import(a):
    st, by_name = state(), {os.path.basename(p): p for p in all_shots()}
    dest = os.path.join(ROOT, "entries", a.entry, "sources")
    os.makedirs(dest, exist_ok=True)
    have = [n for n in os.listdir(dest) if re.match(r"\d{2}\.", n)]
    k = len(have)
    for n in a.files:
        n = os.path.basename(n)
        if n not in by_name:
            sys.exit(f"not found: {n}")
        k += 1
        target = os.path.join(dest, f"{k:02d}{os.path.splitext(n)[1].lower()}")
        src = by_name[n]
        inbox = os.path.normcase(os.path.abspath(os.path.join(ROOT, "inbox")))
        if os.path.normcase(os.path.abspath(src)).startswith(inbox + os.sep):
            shutil.move(src, target)  # inbox files move; WoW folder files are only copied
        else:
            shutil.copy2(src, target)
        st[n] = {"status": "used", "entry": a.entry, "as": os.path.relpath(target, os.path.join(ROOT, "entries", a.entry)).replace("\\", "/"),
                 "time": shot_time(src).isoformat(timespec="seconds")}
        print(f"{n} -> entries/{a.entry}/{st[n]['as']}")
    save(st)


def cmd_skip(a):
    st, by_name = state(), {os.path.basename(p): p for p in all_shots()}
    for n in a.files:
        n = os.path.basename(n)
        st[n] = {"status": "skipped", "why": a.why or "", "time": shot_time(by_name[n]).isoformat(timespec="seconds") if n in by_name else None}
        print(f"skipped {n}")
    save(st)


def journal_copy(info):
    """Where the journal keeps its copy of a used screenshot."""
    if info.get("entry") == "worldpvp":
        return os.path.join(ROOT, info["as"])
    return os.path.join(ROOT, "entries", info["entry"], info["as"])


def sha(p):
    import hashlib
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def cmd_tidy(a):
    """Screenshots the journal uses live in one place, the journal (user, 2026-11-29): delete the WoW
    folder's original of each "used" screenshot once the journal holds a byte-identical copy. Skipped
    and unhandled screenshots, and anything not in the state file, are never touched."""
    st, out = state(), {"deleted": [], "kept": []}
    wow = folders()[0] if folders() and not folders()[0].startswith(os.path.join(ROOT, "inbox")) else None
    if not wow:
        sys.exit("no WoW Screenshots folder on this machine")
    for n, info in sorted(st.items()):
        if info.get("status") != "used" or not info.get("entry"):
            continue
        src, dst = os.path.join(wow, n), journal_copy(info)
        if not os.path.exists(src):
            continue
        if os.path.exists(dst) and sha(src) == sha(dst):
            if not a.dry:
                os.remove(src)
            out["deleted"].append(n)
        else:
            out["kept"].append({"file": n, "why": "the journal copy is missing or different"})
    out["dry"] = a.dry
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_list(a):
    print(json.dumps(state(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("new"); p.add_argument("--gap", type=int, default=30); p.set_defaults(f=cmd_new)
    p = sp.add_parser("sheet"); p.add_argument("group", type=int); p.add_argument("--gap", type=int, default=30); p.set_defaults(f=cmd_sheet)
    p = sp.add_parser("import"); p.add_argument("entry"); p.add_argument("files", nargs="+"); p.set_defaults(f=cmd_import)
    p = sp.add_parser("skip"); p.add_argument("files", nargs="+"); p.add_argument("--why"); p.set_defaults(f=cmd_skip)
    p = sp.add_parser("list"); p.set_defaults(f=cmd_list)
    p = sp.add_parser("tidy"); p.add_argument("--dry", action="store_true"); p.set_defaults(f=cmd_tidy)
    a = ap.parse_args(); a.f(a)
