"""python mk_arm.py ARM HERO_DIR PART(2|4) [ONLY_FILE] -> specs_part<PART>_<ARM>.json, same lineups/seeds/match ids as mk_part2.py / mk_part4.py. ONLY_FILE = json list of [seed,rot] to keep (retries)."""
import json, sys
from pathlib import Path
arm, hero, part = sys.argv[1], sys.argv[2], sys.argv[3]
src = json.loads(Path(__file__).with_name("specs_part%s_%s.json" % (part, "ev3g")).read_text())
keep = {tuple(x) for x in json.loads(Path(sys.argv[4]).read_text())} if len(sys.argv) > 4 else None
out = []
for s in src:
    if keep is not None and (s["tag"]["seed"], s["tag"]["rot"]) not in keep: continue
    s = dict(s); i = s["ids"].index("hero"); b = list(s["bots"]); b[i] = hero; s["bots"] = b; s["tag"] = dict(s["tag"], arm=arm); out.append(s)
name = "specs_part%s_%s%s.json" % (part, arm, "_retry" if keep is not None else "")
Path(__file__).with_name(name).write_text(json.dumps(out)); print(name, len(out))
