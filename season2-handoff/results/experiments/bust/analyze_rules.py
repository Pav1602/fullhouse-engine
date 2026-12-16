"""Price the rules at match level. Usage: analyze_rules.py [RULEDIR=rules] -> rule_tables.md
delta per match = final stack with the rule - original final stack (0 for matches where the rule never vetoes: identical path by construction, not re-run). BB/100 = delta / 400 (400 nominal hands, 100 chips = 1 BB).
CI = bootstrap over (table, seed) clusters (six rotations each), pooled and per family. The first veto of every re-run is checked against the pre-screen."""
import gzip, json, sys, glob, random, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *
rdir = Path(sys.argv[1]) if len(sys.argv) > 1 else BUST / "rules"
ms = [json.loads(l) for l in open(BUST / "matches.jsonl")]; orig = {m["mid"]: m for m in ms}
out = []
def P(s=""): out.append(s); print(s)
rng = random.Random(21)
def boot(items, fam):                     # items: list of (cluster, delta_chips)
    by = collections.defaultdict(float); cnt = collections.defaultdict(int)
    for c, dlt, f in items:
        if fam and f != fam: continue
        by[c] += dlt; cnt[c] += 1
    keys = list(by); n = sum(cnt.values()); m = sum(by.values()) / n / 400.0
    bs = []
    for _ in range(2000):
        s = [rng.choice(keys) for _ in keys]; t = sum(cnt[k] for k in s)
        bs.append(sum(by[k] for k in s) / t / 400.0)
    bs.sort(); return m, bs[50], bs[1949]
P("| rule | info | matches touched / run | vetoes (mean true p of vetoed, mean p used) | pooled BB/100 [95% CI] | ghost | house | bar (>=+3, lower>0, each family >= -1) |"); P("|---|---|---|---|---|---|---|---|")
for which in "ab":
    for info in ("true", "bot"):
        files = sorted(glob.glob(str(rdir / ("rule%s%s_*.json.gz" % (which, info)))))
        first = json.load(open(BUST / ("first_veto_%s_%s.json" % (which, info)))) if (BUST / ("first_veto_%s_%s.json" % (which, info))).exists() else {}
        delta = {m["mid"]: 0 for m in ms}; nv = 0; ptrue = []; pused = []; mism = 0
        for f in files:
            d = json.load(gzip.open(f)); mid = d["match_id"]; delta[mid] = d["final_stacks"]["hero"] - orig[mid]["final"]
            fv = None
            for h in d["hands"]:
                for x in h["dec"]:
                    if "veto" in x:
                        nv += 1; ptrue.append(x["p_true"]); pused.append(x["p_used"])
                        if fv is None: fv = (x["hid"], x["k"])
            if first.get(mid) and list(first[mid]) != list(fv or []): mism += 1
        items = [(m["table"] + "|" + str(m["seed"]), delta[m["mid"]], m["family"]) for m in ms]
        a = boot(items, None); g = boot(items, "ghost"); h = boot(items, "house")
        ok = a[0] >= 3 and a[1] > 0 and g[0] >= -1 and h[0] >= -1
        P("| %s | %s | %d / %d (first-veto mismatches vs pre-screen: %d) | %d (%.2f, %.2f) | %+.2f [%+.2f, %+.2f] | %+.2f [%+.2f, %+.2f] | %+.2f [%+.2f, %+.2f] | %s |" % (
            "(a) calls" if which == "a" else "(b) raises/shoves post-flop", info, len(files), len(ms), mism, nv, sum(ptrue) / max(1, len(ptrue)), sum(x for x in pused if x is not None) / max(1, len(pused)), *a, *g, *h, "PASS" if ok else "no"))
open(BUST / "rule_tables.md", "w").write("\n".join(out))
