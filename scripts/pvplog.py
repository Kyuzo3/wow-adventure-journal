"""World PvP log: copy the open-world PvP records of the Adventure Journal Chronicle add-on into data/worldpvp.json.

  py -I scripts/pvplog.py          # read the add-on's saved file, merge into data/worldpvp.json, print a summary
  py -I scripts/pvplog.py --dry    # same, without writing
  py -I scripts/pvplog.py record <file> <url>   # save the asset URL of an uploaded fight screenshot

Screenshots the add-on recorded during a fight (its "shot" records, e.g. the picture at a killing
blow) are attached to that fight: copied from the WoW Screenshots folder into pvp/shots/ (the folder
is the source of truth), a web copy goes to pvp/shots/web/, and the run prints "to_upload" for the
ones without an asset URL yet (upload like docs/PUBLISHING.md, then "record").

data/worldpvp.json is the source of truth (committed). The add-on's saved file only keeps the newest
records, so encounters already in the JSON are kept even when the game has dropped them; ones read
again are replaced by the fresh copy. build.py puts this file into site/data/journal.json ("worldpvp").

What goes in (per character, by the journal slug):
  encounters  one per fight in the open world (no dungeon, raid or battleground). Parts of one fight
              split by a reset (same enemy again within 5 minutes) are joined, unless someone died: a death (yours
              or an enemy's) ends a fight, and the same enemy again after it is a new fight. Kill and death records
              that fall inside a fight are attached to it; ones outside any fight become their own
              encounter. result: win (you or your group killed an enemy, you lived), loss (you died,
              no kill), trade (both), none (nobody died).
  duels       every duel with its winner. Duels the add-on missed can be added by hand (same fields,
              "by_hand": true); they are kept.
  ignored     encounter ids the player said not to count: never written, even when read again.
  hk_total    the game's lifetime honorable-kills counter, the last value seen.
Big battles (more than BIG players on one side) are left out: those become adventures instead.
Nothing is invented: names, levels, guilds come only from the add-on's records.
"""
import importlib.util, json, os, shutil, subprocess, sys, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import KIT, ROOT  # noqa: E402  (ROOT = your journal folder, KIT = this kit)
OUT = os.path.join(ROOT, "data", "worldpvp.json")
SHOTS = os.path.join(ROOT, "pvp", "shots")
MERGE_GAP = 300     # seconds: the same enemy again within this is the same fight (a reset)
ATTACH_SLACK = 8    # seconds around a fight a kill or death still belongs to it
BIG = 6             # more enemies or allies than this: a big battle (an adventure), not logged here

spec = importlib.util.spec_from_file_location("wowdata", os.path.join(KIT, "scripts", "wowdata.py"))
wowdata = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wowdata)


def rd(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def char_slugs():
    out = {}
    import glob
    for p in glob.glob(os.path.join(ROOT, "characters", "*", "character.json")):
        d = rd(p)
        out[d["name"].lower()] = d["slug"]
    return out


def full(p):
    """A player's full in-game name: first name + surname (Forever has surnames, no realms)."""
    return " ".join(x for x in (p.get("n"), p.get("rl")) if x)


def person(p):
    o = {"name": full(p), "class": (p.get("c") or "").lower() or None, "race": p.get("r"), "level": p.get("l"),
         "guild": p.get("g"), "faction": p.get("f"), "seen": p.get("how")}
    for k in ("dmg_taken", "dmg_by_me", "dmg_to_me", "dmg_by_others", "spells_by_me", "spells_to_me", "died"):
        if p.get(k) is not None:
            o[k] = p[k]
    return {k: v for k, v in o.items() if v is not None}


def night(t):
    """The play night a moment belongs to: before 06:00 counts to the day before."""
    d = datetime.datetime.fromtimestamp(t)
    if d.hour < 6:
        d -= datetime.timedelta(days=1)
    return d.strftime("%Y-%m-%d")


def hm(t):
    return datetime.datetime.fromtimestamp(t).strftime("%H:%M")


def victim_name(v):
    if isinstance(v, dict):
        return v.get("n") or "?"
    return str(v or "?")


def merge_people(a, b):
    by = {x["name"]: x for x in a}
    for p in b:
        q = by.get(p["name"])
        if not q:
            a.append(p); by[p["name"]] = p
            continue
        seen = set((q.get("seen") or "").split(",")) | set((p.get("seen") or "").split(","))
        q["seen"] = ",".join(sorted(s for s in seen if s))
        for k in ("class", "race", "level", "guild", "faction"):
            if p.get(k) and not q.get(k):
                q[k] = p[k]
        for k in ("dmg_taken", "dmg_by_me", "dmg_to_me"):
            if p.get(k):
                q[k] = q.get(k, 0) + p[k]
        for field in ("dmg_by_others", "spells_by_me", "spells_to_me"):
            if p.get(field):
                o = q.setdefault(field, {})
                for n, v in p[field].items():
                    o[n] = o.get(n, 0) + v
        if p.get("died"):
            q["died"] = True
    return a


LABEL = {"killing_blow": "kill", "honor_kill": "honor-kill", "pvp_death": "death"}


def saved_name(sh, enc):
    """The journal's name for a fight picture: when, why, and who, e.g.
    2026-11-29_044811_world-pvp_kill_Blightmane-Kahn.jpg (the game's own name says only the time)."""
    t = datetime.datetime.fromtimestamp(sh["t"]).strftime("%Y-%m-%d_%H%M%S")
    who = sh.get("target")
    if not who and sh.get("reason") == "killing_blow" and enc.get("kills"):
        who = min(enc["kills"], key=lambda k: abs(k.get("t", 0) - sh["t"]) if k.get("t") else 0)["victim"]
    if not who and sh.get("reason") == "pvp_death":
        who = enc.get("killed_by")
    slug = "".join(ch if ch.isalnum() else "-" for ch in (who or "")).strip("-")
    return "_".join(x for x in (t, "world-pvp", LABEL.get(sh.get("reason"), sh.get("reason") or "shot"), slug) if x) + ".jpg"


def merge_me(a, b):
    """Your own meter totals per kind ({kind: {total, spells: {name: amount}}}), added up."""
    if not b:
        return a
    a = a or {}
    for kind, v in b.items():
        if not isinstance(v, dict):
            continue
        slot = a.setdefault(kind, {"total": 0, "spells": {}})
        slot["total"] += v.get("total") or 0
        for n, x in (v.get("spells") or {}).items():
            slot["spells"][n] = slot["spells"].get(n, 0) + x
    return a


def level_at(events):
    """Your level at a moment: the last login or level-up the add-on saw before it (None before the first)."""
    marks = sorted((e["t"], e["level"]) for e in events if e.get("k") in ("login", "level") and e.get("level") and e.get("t"))
    def at(t):
        lv = None
        for mt, ml in marks:
            if mt > t:
                break
            lv = ml
        return lv
    return at


def split_at_deaths(f):
    """Someone dying ends a fight. The add-on joins a fight's "resets" (same enemy again within 5 minutes)
    even across a death, so a fight is cut: at each of your deaths before its end, and at each kill of an
    enemy who is killed again later in it (he came back after dying: a new fight). A part's enemies are the
    ones targeting you when you died and the ones killed in it. Damage numbers cover the whole fight, so the
    parts don't carry them."""
    deaths = [d for d in f.get("deaths") or [] if d["t"] < f["end"] - ATTACH_SLACK]
    rekills = [k for k in f["kills"] if k["t"] < f["end"] - ATTACH_SLACK
               and any(o["victim"] == k["victim"] and o["t"] > k["t"] + ATTACH_SLACK for o in f["kills"])]
    cuts = sorted([{"t": d["t"], "death": d} for d in deaths] + [{"t": k["t"], "kill": k} for k in rekills
                   if not any(abs(d["t"] - k["t"]) <= ATTACH_SLACK for d in deaths)], key=lambda c: c["t"])
    if not cuts:
        return [f]
    by_name = {p["name"]: p for p in f["enemies"]}
    def bare(n):
        p = by_name.get(n) or next((q for q in f["enemies"] if q["name"].split(" ")[0] == n.split(" ")[0]), {"name": n})
        return {k: v for k, v in p.items() if not k.startswith("dmg_") and not k.startswith("spells_")}
    died_at_end = any(d["t"] >= f["end"] - ATTACH_SLACK for d in f.get("deaths") or [])
    bounds = [c["t"] for c in cuts] + [f["end"]]
    parts, lo = [], f["start"]
    for i, hi in enumerate(bounds):
        last = i == len(cuts)
        cut = None if last else cuts[i]
        kills = [k for k in f["kills"] if lo - (ATTACH_SLACK if i == 0 else 0) <= k["t"] <= hi + (ATTACH_SLACK if last else 0)]
        died = died_at_end if last else bool(cut.get("death"))
        if last and not kills and not died:
            break  # nothing happened after the last cut
        names = list(cut["death"]["by"]) if cut and cut.get("death") else []
        for k in kills:
            if k["victim"] not in names:
                names.append(k["victim"])
        people = []
        for n in names or [p["name"] for p in f["enemies"]]:
            q = bare(n)
            if q["name"] not in [x["name"] for x in people]:
                people.append(q)
        shots = [x for x in f.get("shots") or [] if lo - (ATTACH_SLACK if i == 0 else 0) <= x["t"] <= hi + (ATTACH_SLACK if last else 2)]
        parts.append({**f, "start": lo, "end": hi, "kills": kills, "died": died,
                      "enemies": people, "shots": shots or None,
                      "me": None, "parts": 1, "parts_read": 0, "resets": 0, "hk": f["hk"] if last else 0,
                      "killed_by": None, "killing_spell": None})  # the add-on's killer is for one of the deaths, unknown which
        lo = hi + 3  # the screenshot comes a second after the death or kill: it stays with it
    return parts


def build_char(events):
    my_level = level_at(events)
    world = [e for e in events if not e.get("inst") and not e.get("it")]
    ends = sorted(e["t"] for e in world if e.get("k") in ("kill", "death") and e.get("t"))
    fights, loose, duels, hk_total, hk_at, shots = [], [], [], None, None, []
    for e in world:
        k = e.get("k")
        if k == "hk" and e.get("total") is not None:
            hk_total, hk_at = e["total"], e.get("d")
        elif k == "duel":
            duels.append({"id": "duel-%d" % e["t"], "t": e["t"], "night": night(e["t"]), "time": hm(e["t"]),
                          "winner": e.get("winner"), "loser": e.get("loser"), "won": bool(e.get("won")),
                          "fled": bool(e.get("fled")), "zone": e.get("z"), "subzone": e.get("sz"), "my_level": my_level(e["t"])})
        elif k == "pvp_fight" and not e.get("duel"):
            enemies = [person(p) for p in e.get("enemies") or []]
            allies = [full(p) for p in e.get("allies") or []]
            start = e.get("start") or e["t"] - (e.get("dur") or 0)
            prev = fights[-1] if fights else None
            # someone dying ends a fight (you or an enemy): meeting the same enemy again after it is a new
            # fight, not a reset
            ended = prev and (prev["died"] or any(prev["start"] - ATTACH_SLACK <= t <= start for t in ends))
            if prev and not ended and start - prev["end"] <= MERGE_GAP and {p["name"] for p in prev["enemies"]} & {p["name"] for p in enemies}:
                prev["resets"] = prev.get("resets", 0) + 1 + (e.get("resets") or 0)
                merge_people(prev["enemies"], enemies)
                prev["allies"] = sorted(set(prev["allies"]) | set(allies))
                prev["end"] = e["t"]
                prev["hk"] += e.get("hk") or 0
                prev["died"] = prev["died"] or bool(e.get("died"))
                prev["killed_by"] = e.get("killed_by") or prev.get("killed_by")
                prev["killing_spell"] = e.get("killing_spell") or prev.get("killing_spell")
                prev["me"] = merge_me(prev.get("me"), e.get("me"))
                prev["parts_read"] += e.get("meter_parts") or (1 if e.get("meter") == "ok" else 0)
                prev["parts"] += 1 + (e.get("resets") or 0)
                continue
            fights.append({"start": start, "end": e["t"], "enemies": enemies, "allies": sorted(set(allies)),
                           "zone": e.get("z"), "subzone": e.get("sz"), "at": e.get("at"), "hk": e.get("hk") or 0,
                           "died": bool(e.get("died")), "killed_by": e.get("killed_by"), "resets": e.get("resets") or 0,
                           "killing_spell": e.get("killing_spell"), "me": merge_me(None, e.get("me")),
                           "kills": [], "parts": 1 + (e.get("resets") or 0),
                           "parts_read": e.get("meter_parts") or (1 if e.get("meter") == "ok" else 0)})
        elif k in ("kill", "death"):
            loose.append(e)
        elif k == "shot" and e.get("reason") and e.get("reason") != "test":
            shots.append(e)
    # kills and deaths: into the fight they happened in, else their own encounter
    for e in loose:
        t = e["t"]
        home = next((f for f in fights if f["start"] - ATTACH_SLACK <= t <= f["end"] + ATTACH_SLACK), None)
        if e["k"] == "kill":
            kill = {"victim": victim_name(e.get("victim")), "by": "me" if e.get("by") in (None, "me") else str(e.get("by")).split("-")[0],
                    "class": ((e.get("victim") or {}).get("c") or "").lower() or None if isinstance(e.get("victim"), dict) else None}
            kill["t"] = t
            if home:
                if not any(k["victim"] == kill["victim"] and abs(k["t"] - t) <= ATTACH_SLACK for k in home["kills"]):
                    home["kills"].append(kill)
            else:
                v = e.get("victim") if isinstance(e.get("victim"), dict) else {"n": kill["victim"]}
                fights.append({"start": t, "end": t, "enemies": [person({"n": v.get("n"), "c": v.get("c"), "r": v.get("r")})],
                               "allies": [], "zone": e.get("z"), "subzone": e.get("sz"), "at": e.get("at"), "hk": 0,
                               "died": False, "kills": [kill], "resets": 0, "parts": 1, "parts_read": 0, "only_kill": True})
        else:
            if home:
                home["died"] = True
                home.setdefault("deaths", []).append({"t": t, "by": [str(x).split("-")[0] for x in e.get("enemies_targeting_you") or []]})
            else:
                names = [str(x).split("-")[0] for x in e.get("enemies_targeting_you") or []]
                if not names:
                    continue  # died with no enemy player near (a mob, a fall): not PvP
                fights.append({"start": t, "end": t, "enemies": [{"name": n} for n in names], "allies": [],
                               "zone": e.get("z"), "subzone": e.get("sz"), "at": e.get("at"), "hk": 0, "died": True,
                               "kills": [], "resets": 0, "parts": 1, "parts_read": 0, "only_death": True})
    for e in shots:
        home = next((f for f in fights if f["start"] - ATTACH_SLACK <= e["t"] <= f["end"] + ATTACH_SLACK), None)
        if home:
            tgt = e.get("target") if isinstance(e.get("target"), dict) else None
            home.setdefault("shots", []).append({"file": "WoWScrnShot_" + datetime.datetime.fromtimestamp(e["t"]).strftime("%m%d%y_%H%M%S") + ".jpg",
                                                 "t": e["t"], "time": datetime.datetime.fromtimestamp(e["t"]).strftime("%H:%M:%S"), "reason": e.get("reason"),
                                                 "target": full(tgt) if tgt else None})
    fights = [part for f in fights for part in split_at_deaths(f)]
    out = []
    for f in sorted(fights, key=lambda f: f["start"]):
        if len(f["enemies"]) > BIG or len(f["allies"]) > BIG:
            continue
        mine = [k for k in f["kills"] if k["by"] == "me"]
        kills = len(f["kills"])
        result = "trade" if kills and f["died"] else "win" if kills else "loss" if f["died"] else "none"
        enc = {"id": "pvp-%d" % f["start"], "t": f["start"], "night": night(f["start"]), "time": hm(f["start"]),
               "dur": max(0, f["end"] - f["start"]), "zone": f["zone"], "subzone": f["subzone"], "at": f["at"],
               "enemies": f["enemies"], "allies": f["allies"] or None, "kills": f["kills"] or None,
               "my_kills": len(mine), "died": f["died"], "killed_by": f.get("killed_by"), "resets": f["resets"] or None,
               "killing_spell": f.get("killing_spell"), "me": f.get("me") or None,
               "hk": f["hk"] or None, "result": result, "shots": f.get("shots"), "my_level": my_level(f["start"])}
        # damage numbers only when the meter gave every part of the fight; otherwise say they are partial
        if any(p.get("dmg_taken") is not None for p in f["enemies"]):
            enc["damage"] = "complete" if f["parts_read"] >= f["parts"] else "partial"
        out.append({k: v for k, v in enc.items() if v is not None})
    return out, duels, hk_total, hk_at


def main():
    dry = "--dry" in sys.argv
    cfg = wowdata.config()
    if not cfg or not os.path.isdir(cfg.get("wow_dir", "")):
        sys.exit("WoW folder not found on this machine (config/local.json)")
    sv_path, sv = wowdata.chronicle_db(cfg)
    if not os.path.exists(sv_path):
        sys.exit("no Adventure Journal Chronicle saved file yet (the game writes it on /reload or logout)")
    slugs = char_slugs()
    store = rd(OUT, {"_about": "World PvP log from the Adventure Journal Chronicle add-on; made by scripts/pvplog.py, kept forever.",
                     "characters": {}})
    summary = {}
    for key, c in (sv.get("chars") or {}).items():
        slug = slugs.get(key.split("-")[0].lower())
        if not slug:
            continue
        enc, duels, hk_total, hk_at = build_char(c.get("events") or [])
        # the character's level on the page follows the game (newest login or level-up the add-on saw)
        lv = level_at(c.get("events") or [])(9e12)
        cp = os.path.join(ROOT, "characters", slug, "character.json")
        if lv and not dry and os.path.exists(cp):
            ch = rd(cp)
            if (ch.get("level") or 0) < lv:
                ch["level"] = lv
                with open(cp, "w", encoding="utf-8") as fh:
                    json.dump(ch, fh, indent=2, ensure_ascii=False)
                    fh.write(chr(10))
        cur = store["characters"].setdefault(slug, {"encounters": [], "duels": []})
        def merge(old, new):
            by = {x["id"]: x for x in old}
            # a fight read again may now start earlier (joined after a reset): drop old parts inside it
            for n in new:
                for x in list(by.values()):
                    if x["id"] != n["id"] and n["t"] <= x["t"] <= n["t"] + n.get("dur", 0) and x.get("night") == n.get("night"):
                        del by[x["id"]]
                # combat log totals (scripts/combatlog.py) stay, unless the fight's span changed (then they'd be wrong)
                if by.get(n["id"], {}).get("log") and not n.get("log") and by[n["id"]].get("dur") == n.get("dur"):
                    n["log"] = by[n["id"]]["log"]
                by[n["id"]] = n
            return sorted(by.values(), key=lambda x: x["t"])
        # fights the player said not to count (e.g. a duel the guards broke up, read as a death)
        skip = set(cur.get("ignored") or [])
        # a death with no enemy player (a mob, a fall) is not PvP: older runs kept some as "losses"
        cur["encounters"] = [x for x in merge(cur.get("encounters", []), [x for x in enc if x["id"] not in skip])
                             if x["id"] not in skip and (x.get("enemies") or x.get("kills"))]
        cur["duels"] = merge(cur.get("duels", []), duels)
        if hk_total is not None:
            cur["hk_total"], cur["hk_total_seen"] = hk_total, hk_at
        if c.get("stats"):  # the game's own statistics (e.g. "Total Killing Blows"), read by the add-on
            cur["game_stats"], cur["game_stats_seen"] = c["stats"], c.get("statsAt")
        summary[slug] = {"encounters": len(cur["encounters"]), "new_or_updated": len(enc), "duels": len(cur["duels"]),
                         "hk_total": cur.get("hk_total")}
    pending, used = [], {}
    shot_dir = os.path.join(cfg["wow_dir"], "Screenshots")
    pub = store.setdefault("published", {})
    for slug, c in store["characters"].items():
        for enc in c.get("encounters", []):
            keep = []
            for sh in enc.get("shots") or []:
                dst = os.path.join(SHOTS, saved_name(sh, enc))
                src = os.path.join(shot_dir, sh["file"])
                old = os.path.join(SHOTS, sh["file"])   # copies made before the naming rule
                if not dry and os.path.exists(old) and not os.path.exists(dst):
                    os.replace(old, dst)
                # saved before under another name (the fight was read differently then): same moment, rename it
                same = [x for x in (os.listdir(SHOTS) if os.path.isdir(SHOTS) else [])
                        if x.startswith(os.path.basename(dst).split("_world-pvp_")[0] + "_world-pvp_" + LABEL.get(sh.get("reason"), sh.get("reason") or "shot"))]
                if not dry and not os.path.exists(dst) and len(same) == 1:
                    os.replace(os.path.join(SHOTS, same[0]), dst)
                if not os.path.exists(dst) and os.path.exists(src) and not dry:
                    os.makedirs(SHOTS, exist_ok=True)
                    shutil.copyfile(src, dst)
                if not os.path.exists(dst) and not os.path.exists(src):
                    continue  # the game saved no file for it (a failed screenshot): leave it out
                keep.append(sh)
                if not dry and os.path.exists(dst):
                    used[sh["file"]] = {"status": "used", "entry": "worldpvp", "as": "pvp/shots/" + os.path.basename(dst),
                                        "time": datetime.datetime.fromtimestamp(sh["t"]).isoformat(timespec="seconds")}
                if not dry and sh["file"] not in pub:
                    web = os.path.join(SHOTS, "web", sh["file"])
                    if not os.path.exists(web):
                        os.makedirs(os.path.dirname(web), exist_ok=True)
                        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                                        os.path.join(KIT, "scripts", "webimg.ps1"), "-In", dst, "-Out", web,
                                        "-Max", "2560", "-Quality", "93"], check=True, capture_output=True)
                    pending.append({"file": sh["file"], "upload": os.path.relpath(web, KIT).replace("\\", "/")})
            if keep:
                enc["shots"] = keep
            else:
                enc.pop("shots", None)
    if used:  # the screenshots inbox (data/screenshots.json) knows them as used by the World PvP log
        state_path = os.path.join(ROOT, "data", "screenshots.json")
        st = rd(state_path, {})
        st.update({k: v for k, v in used.items() if st.get(k, {}).get("status") != "used" or st[k].get("entry") == "worldpvp"})
        with open(state_path, "w", encoding="utf-8") as f:
            json.dump(dict(sorted(st.items())), f, ensure_ascii=False, indent=2)
            f.write("\n")
    store["updated"] = datetime.datetime.now().isoformat(timespec="minutes")
    store["data_saved"] = wowdata.freshness(sv_path)
    if not dry:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump(store, f, ensure_ascii=False, indent=2)
            f.write("\n")
    print(json.dumps({"written": None if dry else os.path.relpath(OUT, ROOT), "characters": summary,
                      "to_upload": pending}, indent=2, ensure_ascii=False))


def record(file, url):
    # Git Bash rewrites "/_blob/..." into "C:/Program Files/Git/_blob/..."; keep only the real part.
    if "/_blob/" in url and not url.startswith("https://"):
        url = url[url.index("/_blob/"):]
    if not url.startswith("/_blob/"):
        sys.exit(f"not an asset URL: {url}")
    store = rd(OUT)
    store.setdefault("published", {})[file] = url
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(store, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("recorded", file)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["record"] and len(sys.argv) == 4:
        record(sys.argv[2], sys.argv[3])
    else:
        main()
