"""Refresh the TRP3 profiles stored in companions/*.json from the add-on data (read-only).

  py -I scripts/refresh_profiles.py          # show what would change
  py -I scripts/refresh_profiles.py --write  # write the changes

For every companion with a "trp3_key", looks the player up in the TRP3 register (the same way as
`wowdata.py player`). A profile found there replaces the stored one when it differs ("profile_saved"
is set to the add-on data's save time). A companion whose profile is not in the register keeps what it
has: a stored profile is never removed, and "profile": null stays null (never invent one).
"""
import glob, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import KIT, ROOT  # noqa: E402  (ROOT = your journal folder, KIT = this kit)
sys.path.insert(0, os.path.join(KIT, "scripts"))
import wowdata  # noqa: E402


def main(write):
    cfg = wowdata.config()
    if not cfg or not os.path.isdir(cfg.get("wow_dir", "")):
        print("WoW folder not found on this machine; nothing to refresh.")
        return
    reg = os.path.join(wowdata.sv_dir(cfg), "totalRP3_Data.lua")
    r = wowdata.load_sv(reg).get("TRP3_Register", {})
    chars, profiles = r.get("character", {}), r.get("profiles", {})
    saved = wowdata.freshness(reg)
    changed, added, missing = [], [], []
    for path in sorted(glob.glob(os.path.join(ROOT, "companions", "*.json"))):
        c = json.load(open(path, encoding="utf-8"))
        key = c.get("trp3_key")
        if not key:
            continue
        hit = next((v for k, v in chars.items() if isinstance(v, dict) and k.lower() == key.lower()), None) \
            or next((v for k, v in chars.items() if isinstance(v, dict) and wowdata.name_match(k, key)), None)
        prof = profiles.get(hit.get("profileID"), {}) if hit else {}
        new = wowdata.summarize_profile(prof.get("player") or prof) if prof else None
        if not new:
            if not c.get("profile"):
                missing.append(c.get("name") or key)
            continue
        if new == c.get("profile"):
            continue
        (added if not c.get("profile") else changed).append(c.get("name") or key)
        if write:
            c["profile"] = new
            c["profile_saved"] = saved
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(c, fh, ensure_ascii=False, indent=2)
                fh.write("\n")
    print(json.dumps({"data_saved": saved, "written": write, "new_profiles": added,
                      "updated_profiles": changed, "still_without_profile": missing}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main("--write" in sys.argv[1:])
