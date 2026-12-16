"""Do the measurement builds play like the builds they stand for?  Run from season2-handoff/ after the rec runs.
(1) arm B of rec_dev/rec_ref (ev11_probe_debug) vs the stored probe runs P1 (seeds 1-10) / R1 (seeds 1-10): hero chip_delta per match;
(2) arm A (ev11_rec_debug, base plays) vs the stored base arm of ev1 T1 / T2 (seeds 1-10).
Different hero ids change the shim seed of the bot's own python random, so exact equality is not guaranteed; the counts are reported."""
import gzip, json
from common import *

def idx(path, arm, names=None):
    out = {}
    for r in load_matches(path):
        t = r["spec"]["tag"]
        if r["status"] == "ok" and t["arm"] == arm and t["seed"] <= 10:
            out[(t["table"], t["seed"], t["rot"])] = (r["chip_delta"][t["hero"]], r["n_hands_played"])
    return out

res = {}
for pop, rec, p1, base in (("dev", OUT / "rec_dev" / "matches.jsonl.gz", EXP / "probe_reraise" / "P1" / "matches.jsonl.gz", EXP / "ev1" / "T1" / "matches.jsonl.gz"),
                           ("ref", OUT / "rec_ref" / "matches.jsonl.gz", EXP / "probe_reraise" / "R1" / "matches.jsonl.gz", EXP / "ev1" / "T2" / "matches.jsonl.gz")):
    for name, a, b in (("probe_vs_P1", idx(rec, "B"), idx(p1, "A")), ("rec_vs_stored_base", idx(rec, "A"), idx(base, "B"))):
        common = sorted(set(a) & set(b))
        eq = sum(1 for k in common if a[k] == b[k])
        res["%s_%s" % (pop, name)] = {"matches": len(common), "equal_chip_delta": eq, "mean_abs_diff_chips": sum(abs(a[k][0] - b[k][0]) for k in common) / max(1, len(common))}
(OUT / "check_equiv.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
