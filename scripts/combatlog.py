"""Combat log: read the game's own combat log files and add per-ability totals to each World PvP fight.

  py -I scripts/combatlog.py           # read <wow_dir>/Logs/WoWCombatLog*.txt, update data/worldpvp.json,
                                       # then delete the log files that are finished (not being written)
  py -I scripts/combatlog.py --keep    # same, but delete nothing
  py -I scripts/combatlog.py --probe   # print the log header and the first lines of each event kind (testing)
  py -I scripts/combatlog.py notable "2026-11-29 05:00" "2026-11-29 06:00"
                                       # the enemy players who stood out in that time (big battles):
                                       # most damage, healing, killing blows, damage taken and survived,
                                       # and how many nights the journal has seen them

The game writes these files itself (what /combatlog does; Warcraft Logs reads the same files); our
Adventure Journal Chronicle add-on turns that on at every login. Add-ons can't read the combat log in game on this
client, but the file on disk has every hit. Only these files are read; the user agreed (2026-11-29)
that they are deleted once read, since they grow fast and the journal keeps only the totals.

For each fight in data/worldpvp.json (open-world PvP, by time window) this adds "log":
  dealt     your damage (and your pet's) to the enemy players of that fight, per ability:
            {ability: [amount, hits, crits]}
  taken     damage each enemy player did to you: {enemy: {ability: [amount, hits, crits]}}
  healing   your effective healing (overheal left out): {ability: [amount, hits, crits]}
Abilities are grouped (every Rake tick is one "Rake" row), as in Warcraft Logs' ability table.

It also keeps every hostile player's totals in 5-minute steps in data/foes.json, kept forever (the log
files are not): {name: {"t": {"<YYYY-MM-DDTHH:MM>|<log file>": [damage, healing, taken, killing blows, deaths]}}}.
That is how the journal knows the enemies who keep coming back and who stood out in a big battle.
"""
import csv, datetime, glob, io, json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import KIT, ROOT  # noqa: E402  (ROOT = your journal folder, KIT = this kit)
PVP = os.path.join(ROOT, "data", "worldpvp.json")
FOES = os.path.join(ROOT, "data", "foes.json")
SLACK = 8               # seconds around a fight that still belong to it
MINE, HOSTILE, PLAYER = 0x1, 0x40, 0x400   # COMBATLOG_OBJECT_AFFILIATION_MINE, REACTION_HOSTILE, TYPE_PLAYER
ADV = 17                # advanced-logging fields after the spell prefix
FINISHED_AFTER = 600    # a log file untouched this long is finished (the game is not writing it)


def cfg():
    with open(os.path.join(ROOT, "config", "local.json"), encoding="utf-8") as f:
        return json.load(f)


def stamp(head, year):
    """'11/29 03:22:41.123' or '11/29/2026 03:22:41.1234-5' -> epoch seconds (local time)."""
    d, t = head.split(" ")[:2]
    parts = d.split("/")
    mo, dy = int(parts[0]), int(parts[1])
    yr = int(parts[2]) if len(parts) > 2 else year
    t = t.split("-")[0].split("+")[0]
    hh, mm, ss = t.split(":")
    sec = float(ss)
    dt = datetime.datetime(yr, mo, dy, int(hh), int(mm), int(sec), int((sec % 1) * 1e6))
    return dt.timestamp()


def is_flag(v, bit):
    try:
        return int(v, 16) & bit == bit
    except (ValueError, TypeError):
        return False


def short(name):
    return (name or "").split("-")[0].strip('"')


def short_full(name):
    """'Swirly-Brows-Roleplay PvP-EU' -> 'Swirly Brows' (WoW Forever names are first-last-realm)."""
    parts = (name or "").strip('"').split("-")
    return " ".join(parts[:2]) if len(parts) >= 3 else parts[0]


def lines(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        for ln in f:
            if "  " in ln:
                head, rest = ln.rstrip("\n").split("  ", 1)
                yield head, rest


def adv_len(row, start):
    """How many advanced fields follow the prefix: they end with posX, posY, uiMapID, facing, level
    (17 fields in older clients, 19 in WoW Forever's log version 22). None if they are not there."""
    for i in range(start + 8, min(len(row) - 5, start + 26)):
        if "." in row[i] and "." in row[i + 1] and row[i + 2].isdigit() and "." in row[i + 3]:
            return i + 5 - start
    return None


def bucket(t):
    d = datetime.datetime.fromtimestamp(t)
    return d.replace(minute=d.minute - d.minute % 5, second=0, microsecond=0).strftime("%Y-%m-%dT%H:%M")


def parse(path, fights, year, foes=None):
    """Adds the file's hits to the fights it overlaps (and every hostile player's totals to foes)."""
    adv, version = False, 0
    fid = os.path.basename(path)

    def foe(name, t, i, v):
        if foes is None or not name or name == "nil":
            return
        n = short_full(name)
        slot = foes.setdefault(n, {"t": {}})["t"].setdefault(bucket(t) + "|" + fid, [0, 0, 0, 0, 0])
        slot[i] += v
    for head, rest in lines(path):
        try:
            row = next(csv.reader(io.StringIO(rest)))
        except Exception:
            continue
        ev = row[0]
        if ev == "COMBAT_LOG_VERSION":
            adv = "ADVANCED_LOG_ENABLED" in row and row[row.index("ADVANCED_LOG_ENABLED") + 1] == "1"
            try:
                version = int(row[1])
            except (ValueError, IndexError):
                version = 0
            continue
        if ev == "UNIT_DIED" and len(row) > 7 and is_flag(row[7], HOSTILE) and is_flag(row[7], PLAYER):
            try:
                foe(row[6], stamp(head, year), 4, 1)
            except Exception:
                pass
            continue
        if not (ev.endswith("_DAMAGE") or ev.endswith("_HEAL")) or ev.startswith("ENVIRONMENTAL") or len(row) < 9:
            continue
        try:
            t = stamp(head, year)
        except Exception:
            continue
        f = next((x for x in fights if x["t"] - SLACK <= t <= x["t"] + x.get("dur", 0) + SLACK), None)
        if not f and foes is None:
            continue
        src, sflags, dst, dflags = row[2], row[3], row[6], row[7]
        if ev.startswith("SWING"):
            ability, rest_i = "Melee", 9
        else:
            ability, rest_i = row[10] if len(row) > 10 else "?", 12
        # WoW Forever writes the advanced fields even when its header says they are off:
        # a GUID where the amount should be means they are there.
        if adv or not row[rest_i:rest_i + 1] or not row[rest_i].lstrip("-").isdigit():
            n = adv_len(row, rest_i)
            rest_i += n if n else ADV
        suf = row[rest_i:]
        if not suf:
            continue
        try:
            amount = int(suf[0])
        except ValueError:
            continue
        # every hostile player, in or out of a listed fight: damage, healing, damage taken, killing blows
        src_foe = is_flag(sflags, HOSTILE) and is_flag(sflags, PLAYER)
        dst_foe = is_flag(dflags, HOSTILE) and is_flag(dflags, PLAYER)
        if ev.endswith("_DAMAGE"):
            over_i = 2 if version >= 21 else 1
            try:
                over = int(suf[over_i])
            except (ValueError, IndexError):
                over = -1
            if src_foe:
                foe(src, t, 0, amount)
                if over > 0 and is_flag(dflags, PLAYER):
                    foe(src, t, 3, 1)
            if dst_foe:
                foe(dst, t, 2, amount)
        elif src_foe:
            try:
                oh = int(suf[2] if len(suf) >= 5 else suf[1])
            except (ValueError, IndexError):
                oh = 0
            foe(src, t, 1, max(0, amount - oh))
        if not f:
            continue
        names = {p["name"]: p["name"] for p in f["enemies"]}
        names.update({p["name"].split(" ")[0]: p["name"] for p in f["enemies"]})
        log = f.setdefault("_log", {"dealt": {}, "taken": {}, "healing": {}})
        if ev.endswith("_DAMAGE"):
            # classic suffix: amount, overkill, school, resisted, blocked, absorbed, critical, ...
            # newer clients put the unmitigated amount after amount: crit moves one place
            # log version 21+: amount, unmitigated, overkill, school, resisted, blocked, absorbed, critical, ...
            ci = 7 if version >= 21 or len(suf) >= 11 else 6
            crit = (suf[ci] if len(suf) > ci else "nil") == "1"
            if is_flag(sflags, MINE) and short(dst) in names or is_flag(sflags, MINE) and dst.strip('"') in names:
                slot = log["dealt"].setdefault(ability, [0, 0, 0])
            elif is_flag(dflags, MINE) and is_flag(sflags, PLAYER) and (short(src) in names or src.strip('"') in names):
                who = names.get(src.strip('"')) or names.get(short(src))
                slot = log["taken"].setdefault(who, {}).setdefault(ability, [0, 0, 0])
            else:
                continue
            slot[0] += amount; slot[1] += 1; slot[2] += 1 if crit else 0
        else:
            if not is_flag(sflags, MINE):
                continue
            # amount, overheal, absorbed, critical  (newer: amount, base, overheal, absorbed, critical)
            new = len(suf) >= 5
            try:
                over = int(suf[2] if new else suf[1])
            except (ValueError, IndexError):
                over = 0
            crit = (suf[4] if new else suf[3] if len(suf) > 3 else "nil") == "1"
            eff = max(0, amount - over)
            if eff <= 0:
                continue
            slot = log["healing"].setdefault(ability, [0, 0, 0])
            slot[0] += eff; slot[1] += 1; slot[2] += 1 if crit else 0


def notable(frm, to):
    """Enemy players who stood out between two times, from data/foes.json."""
    t0 = datetime.datetime.strptime(frm, "%Y-%m-%d %H:%M").strftime("%Y-%m-%dT%H:%M")
    t1 = datetime.datetime.strptime(to, "%Y-%m-%d %H:%M").strftime("%Y-%m-%dT%H:%M")
    foes = json.load(open(FOES, encoding="utf-8")) if os.path.exists(FOES) else {}
    rows = []
    for n, v in foes.items():
        tot = [0, 0, 0, 0, 0]
        for k, x in v["t"].items():
            if t0 <= k.split("|")[0] <= t1:
                tot = [a + b for a, b in zip(tot, x)]
        if any(tot):
            nights = {k[:10] for k in v["t"]}
            rows.append({"name": n, "damage": tot[0], "healing": tot[1], "taken": tot[2], "killing_blows": tot[3],
                         "deaths": tot[4], "nights_seen": len(nights)})
    top = lambda key, f=lambda r: True: [r["name"] for r in sorted(rows, key=lambda r: -r[key]) if r[key] and f(r)][:5]
    print(json.dumps({
        "enemies_seen": len(rows),
        "most_damage": top("damage"), "most_healing": top("healing"), "most_killing_blows": top("killing_blows"),
        "took_most_and_lived": top("taken", lambda r: r["deaths"] == 0),
        "seen_on_most_nights": [r["name"] for r in sorted(rows, key=lambda r: -r["nights_seen"]) if r["nights_seen"] > 1][:5],
        "rows": sorted(rows, key=lambda r: -(r["damage"] + r["healing"]))[:25]}, indent=1, ensure_ascii=False))


def probe(paths):
    for p in paths:
        print("==", p, os.path.getsize(p), "bytes")
        seen = {}
        for head, rest in lines(p):
            ev = rest.split(",", 1)[0]
            if ev not in seen and len(seen) < 25:
                seen[ev] = 1
                print(head, rest[:300])
            elif ev in seen:
                seen[ev] += 1
        print(json.dumps(seen))


def main():
    c = cfg()
    paths = sorted(glob.glob(os.path.join(c["wow_dir"], "Logs", "WoWCombatLog*.txt")))
    if "--probe" in sys.argv:
        probe(paths)
        return
    if sys.argv[1:2] == ["notable"]:
        notable(sys.argv[2], sys.argv[3])
        return
    store = json.load(open(PVP, encoding="utf-8"))
    foes = json.load(open(FOES, encoding="utf-8")) if os.path.exists(FOES) else {}
    fights = [e for ch in store["characters"].values() for e in ch.get("encounters", [])]
    done = []
    for p in paths:
        year = datetime.datetime.fromtimestamp(os.path.getmtime(p)).year
        for f in fights:
            f.pop("_log", None)
        fid = os.path.basename(p)
        for v in foes.values():  # this file is read again from scratch: drop what it gave before
            for k in [k for k in v["t"] if k.endswith("|" + fid)]:
                del v["t"][k]
        parse(p, fights, year, foes)
        for f in fights:
            lg = f.pop("_log", None)
            if lg and any(lg.values()):
                f["log"] = {k: v for k, v in lg.items() if v}
        done.append(p)
    with open(PVP, "w", encoding="utf-8") as fh:
        json.dump(store, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    foes = {n: v for n, v in foes.items() if v["t"]}
    with open(FOES, "w", encoding="utf-8") as fh:
        json.dump(foes, fh, ensure_ascii=False, indent=1, sort_keys=True)
        fh.write("\n")
    deleted, kept = [], []
    for p in done:
        idle = time.time() - os.path.getmtime(p)
        if "--keep" in sys.argv or idle < FINISHED_AFTER:
            kept.append(os.path.basename(p))
            continue
        try:
            os.remove(p)
            deleted.append(os.path.basename(p))
        except OSError:
            kept.append(os.path.basename(p))   # the game still has it open
    print(json.dumps({"files": [os.path.basename(p) for p in paths],
                      "fights_with_log": sum(1 for f in fights if f.get("log")),
                      "deleted": deleted, "kept": kept}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
