"""Page data for a World PvP-only publish: the live journal.json (read from the artifact) with its
"worldpvp" replaced by data/worldpvp.json, so unapproved adventure drafts in entries/ stay unpublished.

  py -I scripts/pvp_publish_data.py <live journal.json> <out journal.json>
"""
import json, sys, datetime, importlib.util, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from paths import ROOT  # noqa: E402
spec = importlib.util.spec_from_file_location("build", os.path.join(HERE, "build.py"))
b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
live, out = sys.argv[1], sys.argv[2]
d = json.load(open(live, encoding="utf-8"))
d["worldpvp"] = b.pvp_for_page(json.load(open(os.path.join(ROOT, "data", "worldpvp.json"), encoding="utf-8")))
d["generated"] = datetime.datetime.now().isoformat(timespec="minutes")
json.dump(d, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print([e["id"] for e in d["entries"]], sum(len(e.get("shots", [])) for ch in d["worldpvp"].values() if isinstance(ch, dict) for e in ch.get("encounters", [])))
