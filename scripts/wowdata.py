"""Read WoW Forever add-on data (Total RP 3, GnomeLevelUp, Adventure Journal Chronicle) from SavedVariables. Read-only.

Usage (run from the repo root):
  py -I scripts/wowdata.py status              # where the data is and how fresh it is
  py -I scripts/wowdata.py mine                # the user's own characters + their TRP3 profiles
  py -I scripts/wowdata.py player "Name" ...   # other players from the TRP3 register (name or "Name Realm")
  py -I scripts/wowdata.py search "text"       # register entries whose name/title contains text
  py -I scripts/wowdata.py chronicle "2026-11-29 18:00" "2026-11-29 23:59" [--kind=pvp_fight,shot]
                                               # Adventure Journal Chronicle add-on: what happened in that time
                                               # (group joins, BGs, PvP fights, kills, bosses, screenshots)
  py -I scripts/wowdata.py chat "2026-11-29 18:00" "2026-11-29 23:59" [--ch=say,guild]
                                               # Adventure Journal Chronicle: the chat the player saw in that time
                                               # (on by default, /ac chat off; never whispers)
  py -I scripts/wowdata.py whois "Name" ...    # Adventure Journal Chronicle: everyone met, exact name spelling,
                                               # class, race, level, guild, when and how met

Paths come from journal/config/local.json (per machine):
  {"wow_dir": "C:/Program Files (x86)/World of Warcraft/_forever_", "account": "12345678#1"}
If the WoW folder is missing (another machine, cloud), every command says so and exits 0.
The script never writes under the WoW folder.
"""
import json, os, re, sys, glob, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import KIT, ROOT  # noqa: E402  (ROOT = your journal folder, KIT = this kit)
CONFIG = os.path.join(ROOT, "config", "local.json")


# ---------- Lua SavedVariables parser ----------
class Lua:
    def __init__(self, s):
        self.s, self.i, self.n = s, 0, len(s)

    def ws(self):
        s, n = self.s, self.n
        while self.i < n:
            c = s[self.i]
            if c in " \t\r\n,;":
                self.i += 1
            elif s.startswith("--", self.i):
                j = s.find("\n", self.i)
                self.i = n if j < 0 else j + 1
            else:
                break

    def string(self):
        q = self.s[self.i]; self.i += 1
        out = []
        while True:
            c = self.s[self.i]
            if c == "\\":
                nx = self.s[self.i + 1]
                if nx.isdigit():
                    m = re.match(r"\d{1,3}", self.s[self.i + 1:])
                    out.append(chr(int(m.group())))
                    self.i += 1 + len(m.group())
                    continue
                out.append({"n": "\n", "t": "\t", "r": "\r", "\n": "\n"}.get(nx, nx))
                self.i += 2
            elif c == q:
                self.i += 1
                return "".join(out)
            else:
                out.append(c); self.i += 1

    def value(self):
        self.ws()
        c = self.s[self.i]
        if c in "\"'":
            return self.string()
        if c == "{":
            return self.table()
        m = re.compile(r"-?(0x[0-9a-fA-F]+|\d+\.?\d*(e[-+]?\d+)?|\.\d+)|true|false|nil").match(self.s, self.i)
        if not m:
            raise ValueError(f"bad token at {self.i}: {self.s[self.i:self.i+40]!r}")
        self.i = m.end(); t = m.group()
        if t == "true": return True
        if t == "false": return False
        if t == "nil": return None
        if "0x" in t: return int(t, 16)
        f = float(t)
        return int(f) if f.is_integer() and "." not in t and "e" not in t else f

    def table(self):
        self.i += 1
        d, arr = {}, []
        while True:
            self.ws()
            if self.s[self.i] == "}":
                self.i += 1
                break
            if self.s[self.i] == "[":
                self.i += 1
                k = self.value(); self.ws()
                self.i += 1  # ]
                self.ws(); self.i += 1  # =
                d[k] = self.value()
            else:
                m = re.compile(r"([A-Za-z_]\w*)\s*=(?!=)").match(self.s, self.i)
                if m:
                    self.i = m.end(); d[m.group(1)] = self.value()
                else:
                    arr.append(self.value())
        if arr and not d:
            return arr
        for idx, v in enumerate(arr, 1):
            d[idx] = v
        if d and all(isinstance(k, int) for k in d) and sorted(d) == list(range(1, len(d) + 1)):
            return [d[k] for k in sorted(d)]
        return d


def load_sv(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        s = f.read()
    out, p = {}, Lua(s)
    while True:
        p.ws()
        m = re.compile(r"([A-Za-z_]\w*)\s*=").match(s, p.i)
        if not m:
            break
        p.i = m.end()
        out[m.group(1)] = p.value()
    return out


# ---------- helpers ----------
def config():
    if not os.path.exists(CONFIG):
        return None
    with open(CONFIG, encoding="utf-8") as f:
        return json.load(f)


def chronicle_file(cfg):
    """The Adventure Journal Chronicle add-on's saved file, or the newest one under an earlier name."""
    from paths import ADDON, OLD_ADDONS
    d = sv_dir(cfg)
    for name in [ADDON] + [n for n, _ in OLD_ADDONS]:
        if os.path.exists(os.path.join(d, name + ".lua")):
            return os.path.join(d, name + ".lua")
    return os.path.join(d, ADDON + ".lua")


def chronicle_db(cfg):
    """(path, saved records) of the add-on; ({} when the game has not saved any yet)."""
    from paths import ADDON_DB, OLD_ADDONS
    p = chronicle_file(cfg)
    if not os.path.exists(p):
        return p, {}
    sv = load_sv(p)
    for var in [ADDON_DB] + [v for _, v in OLD_ADDONS]:
        if sv.get(var):
            return p, sv[var]
    return p, {}


def sv_dir(cfg):
    return os.path.join(cfg["wow_dir"], "WTF", "Account", cfg["account"], "SavedVariables")


def clean(t):
    """Strip WoW/TRP3 markup from profile text."""
    if not isinstance(t, str):
        return t
    t = re.sub(r"\|c[0-9a-fA-F]{8}|\|r|\|T[^|]*\|t|\|A[^|]*\|a", "", t)
    t = re.sub(r"\{/?(col|h[123]|p|link|icon|img)[^}]*\}", "", t)
    return t.strip()


PS_PRESETS = {1: ("Chaotic", "Lawful"), 2: ("Chaste", "Lustful"), 3: ("Forgiving", "Vindictive"),
              4: ("Altruistic", "Selfish"), 5: ("Sincere", "Deceitful"), 6: ("Gentle", "Brutal"),
              7: ("Superstitious", "Rational"), 8: ("Renegade", "Paragon"), 9: ("Cautious", "Impulsive"),
              10: ("Ascetic", "Bon vivant"), 11: ("Valorous", "Spineless")}


def summarize_profile(p):
    """Flatten a TRP3 profile (player/register) into readable fields."""
    if not p:
        return None
    ch = p.get("characteristics", {}) or {}
    ab = p.get("about", {}) or {}
    mi = p.get("misc", {}) or {}
    cu = p.get("character", {}) or {}
    out = {
        "first_name": clean(ch.get("FN")), "last_name": clean(ch.get("LN")),
        "title": clean(ch.get("TI")), "full_title": clean(ch.get("FT")),
        "race": clean(ch.get("RA")), "class": clean(ch.get("CL")),
        "age": clean(ch.get("AG")), "eye_color": clean(ch.get("EC")),
        "height": clean(ch.get("HE")), "weight": clean(ch.get("WE")),
        "birthplace": clean(ch.get("BP")), "residence": clean(ch.get("RE")),
        "pronouns": clean(ch.get("PN")), "name_color": ch.get("CH"),
        "extra": [{"name": clean(x.get("NA")), "value": clean(x.get("VA"))} for x in (ch.get("MI") or []) if isinstance(x, dict)],
        # TRP3 personality sliders: preset ID -> (left, right) trait names; V2 is 0..20 (10 = neutral).
        # Direction is not verified: quote both trait names, don't overclaim which side the value favours.
        "personality": [{"traits": f"{clean(x.get('LT')) or PS_PRESETS.get(x.get('ID'), ('?', '?'))[0]} / {clean(x.get('RT')) or PS_PRESETS.get(x.get('ID'), ('?', '?'))[1]}",
                         "value_0_20": x.get("V2", x.get("VA"))} for x in (ch.get("PS") or []) if isinstance(x, dict)],
        "currently": clean(cu.get("CU")), "ooc": clean(cu.get("CO")),
        "rp_status": {1: "in character", 2: "out of character"}.get(cu.get("RP")),
    }
    # About: template 1 = free text (T1.TX), template 2 = blocks, template 3 = physical/personality/history
    t1 = (ab.get("T1") or {}).get("TX")
    t2 = [clean(b.get("TX")) for b in (ab.get("T2") or []) if isinstance(b, dict) and b.get("TX")]
    t3 = ab.get("T3") or {}
    # TRP3 shows only the template the player picked (TE); text left in the other templates is hidden
    # in game, so it is hidden here too.
    te = ab.get("TE")
    use = lambda n: te is None or te == n
    out["about"] = {
        "text": clean(t1) if use(1) else None,
        "blocks": (t2 or None) if use(2) else None,
        "appearance": clean((t3.get("PH") or {}).get("TX")) if use(3) else None,
        "personality": clean((t3.get("PS") or {}).get("TX")) if use(3) else None,
        "history": clean((t3.get("HI") or {}).get("TX")) if use(3) else None,
        "template": te,
    }
    out["glance"] = [{"title": clean(g.get("TI")), "text": clean(g.get("TX"))}
                     for g in (mi.get("PE") or {}).values() if isinstance(g, dict) and g.get("AC")] if isinstance(mi.get("PE"), dict) else []
    out["style"] = mi.get("ST") or None

    def prune(x):
        if isinstance(x, dict):
            return {k: prune(v) for k, v in x.items() if v not in (None, "", [], {}) and prune(v) not in (None, "", [], {})}
        if isinstance(x, list):
            return [prune(v) for v in x if v not in (None, "", [], {})]
        return x
    return prune(out)


def name_match(key, wanted):
    k, w = key.lower(), wanted.lower().replace("-", " ")
    return k == w or k.split(" ")[0] == w


def freshness(path):
    ts = datetime.datetime.fromtimestamp(os.path.getmtime(path))
    return ts.isoformat(timespec="minutes")


# ---------- commands ----------
def main():
    cfg = config()
    if not cfg or not os.path.isdir(cfg.get("wow_dir", "")):
        print(json.dumps({"available": False, "reason": "WoW folder not found on this machine (config/local.json). "
                          "Skip add-on data; ask the user for the details instead."}, indent=2))
        return
    d = sv_dir(cfg)
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    trp = os.path.join(d, "totalRP3.lua")
    reg = os.path.join(d, "totalRP3_Data.lua")

    if cmd == "status":
        files = {os.path.basename(p): freshness(p) for p in [trp, reg, os.path.join(d, "GnomeLevelUp.lua"), chronicle_file(cfg)] if os.path.exists(p)}
        chars = [os.path.basename(p) for p in glob.glob(os.path.join(cfg["wow_dir"], "WTF", "Account", cfg["account"], "*", "*")) if os.path.isdir(p) and "-" in os.path.basename(p)]
        print(json.dumps({"available": True, "saved_variables_last_written": files, "character_folders": chars,
                          "note": "Add-on data is only saved on /reload or logout."}, indent=2))
        return

    if cmd == "mine":
        sv = load_sv(trp)
        chars, profiles = sv.get("TRP3_Characters", {}), sv.get("TRP3_Profiles", {})
        out = {}
        for key, c in chars.items():
            pid = c.get("profileID")
            p = profiles.get(pid, {})
            out[key] = {"profile_id": pid, "profile_name": p.get("profileName"), "profile": summarize_profile(p.get("player"))}
        print(json.dumps({"data_saved": freshness(trp), "characters": out}, indent=2, ensure_ascii=False))
        return

    if cmd in ("player", "search"):
        r = load_sv(reg).get("TRP3_Register", {})
        characters, profiles = r.get("character", {}), r.get("profiles", {})
        out = {}
        for q in sys.argv[2:]:
            for key, c in characters.items():
                hit = name_match(key, q) if cmd == "player" else q.lower() in key.lower()
                prof = profiles.get(c.get("profileID"), {}) if isinstance(c, dict) else {}
                if cmd == "search" and not hit:
                    s = summarize_profile(prof.get("player") or prof) or {}
                    hit = q.lower() in json.dumps([s.get("first_name"), s.get("last_name"), s.get("title")]).lower()
                if hit:
                    info = {k: c.get(k) for k in ("race", "class", "guild", "faction", "gender", "roleplayExperience") if c.get(k) is not None}
                    out[key] = {"character": info, "profile": summarize_profile(prof.get("player") or prof),
                                "profile_seen": datetime.datetime.fromtimestamp(prof["time"]).isoformat(timespec="minutes") if isinstance(prof.get("time"), (int, float)) else None}
        print(json.dumps({"data_saved": freshness(reg), "found": out or None}, indent=2, ensure_ascii=False))
        return

    if cmd == "chat":
        kc, db = chronicle_db(cfg)
        args = [a for a in sys.argv[2:] if not a.startswith("--")]
        frm = args[0] if args else ""
        to = args[1] if len(args) > 1 else "9999"
        if len(to) == 10:
            to += " 23:59:59"
        chans = [a[5:].split(",") for a in sys.argv[2:] if a.startswith("--ch=")]
        chans = set(chans[0]) if chans else None
        out = {}
        for char, c in (db.get("chars", {}) or {}).items():
            lines = []
            for x in (c.get("chat") or []):
                if not isinstance(x, dict) or not (frm <= str(x.get("d", "")) <= to):
                    continue
                if chans is not None and x.get("ch") not in chans:
                    continue
                m = re.sub(r"\|H[^|]*\|h(.*?)\|h", r"\1", str(x.get("m", "")))
                lines.append({k: v for k, v in (("d", x.get("d")), ("ch", x.get("ch")), ("who", x.get("n")),
                              ("text", clean(m)), ("lang", x.get("lang")), ("zone", x.get("z")), ("sub", x.get("sz"))) if v})
            if lines:
                out[char] = lines
        print(json.dumps({"data_saved": freshness(kc) if os.path.exists(kc) else None, "from": frm or None, "to": to,
                          "note": "Chat the player saw, kept by the add-on (on by default; /ac chat off). Private: "
                                  "never into the page or website except lines quoted in an approved story. Never whispers or public channels. Quote it exactly; who = sender "
                                  "as Name-Realm (the realm part is the surname on this game).",
                          "chat": out or None}, indent=2, ensure_ascii=False))
        return

    if cmd in ("chronicle", "whois"):
        kc, db = chronicle_db(cfg)
        if not os.path.exists(kc):
            print(json.dumps({"available": False, "reason": "No Adventure Journal Chronicle data yet (add-on not installed, "
                              "or the game has not saved it: /reload or log out)."}, indent=2))
            return
        if cmd == "whois":
            people = db.get("people", {}) or {}
            out = {}
            for q in sys.argv[2:]:
                ql = q.lower()
                for key, p in people.items():
                    if ql == key.lower() or ql == key.split("-")[0].lower() or (len(ql) >= 3 and ql in key.lower()):
                        out[key] = p
            print(json.dumps({"data_saved": freshness(kc), "found": out or None}, indent=2, ensure_ascii=False))
            return
        args = [a for a in sys.argv[2:] if not a.startswith("--")]
        frm = args[0] if args else ""
        to = args[1] if len(args) > 1 else "9999"
        if len(to) == 10:
            to += " 23:59:59"
        kinds = [a[7:].split(",") for a in sys.argv[2:] if a.startswith("--kind=")]
        kinds = set(kinds[0]) if kinds else None
        out = {}
        for char, c in (db.get("chars", {}) or {}).items():
            ev = [e for e in (c.get("events") or []) if isinstance(e, dict) and frm <= str(e.get("d", "")) <= to
                  and (kinds is None or e.get("k") in kinds)]
            if ev:
                out[char] = ev
        print(json.dumps({"data_saved": freshness(kc), "from": frm or None, "to": to,
                          "note": "how/ev say how a player was seen. party_kill is proof. you_targeted / "
                                  "targeting_you are hints (maybe a mob fight with that player targeted): "
                                  "confirm with the user unless the same record has kills, hk or died. "
                                  "honor_message, nearby, near_shot only mean the player was close. "
                                  "pvp_fight: resets = times the fight was broken off and resumed with the same "
                                  "enemy within 5 min (one fight). dmg_* come from the game's damage meter: "
                                  "dmg_taken (all damage the enemy took), dmg_by_me, dmg_by_others, dmg_to_me; "
                                  "killed_by = source of the hit that killed you; enemy died = the meter saw them die (by anyone); "
                                  "meter = whether it could be read; meter_parts = parts with numbers (if less than "
                                  "resets + 1, the totals miss a part: say so, never present them as complete).",
                          "events": out or None}, indent=2, ensure_ascii=False))
        return

    sys.exit(__doc__)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
