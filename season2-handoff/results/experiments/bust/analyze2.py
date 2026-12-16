"""Phase-2 tables: estimator error at the priced decisions, and match-level price of every rule x estimator. Usage: analyze2.py [DIR=rules2] -> rule2_tables.md"""
import gzip, json, sys, glob, random, collections
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_jobs2 as MJ
from lib import *
import est, rules2
rdir = Path(sys.argv[1]) if len(sys.argv) > 1 else BUST / "rules2"
ms = [json.loads(l) for l in open(BUST / "matches.jsonl")]; orig = {m["mid"]: m for m in ms}
out = []
def P(s=""): out.append(s); print(s)
# ---- 1. estimator error at the priced decisions (original paths, seeds 201-206)
P("### Equity error at the priced decisions (original paths; |estimate - true equity|; E1/E4 fitted on the other family)\n")
P("| rule scope | priced for | n decisions | mean true eq | " + " | ".join("MAE %s (n)" % e for e in ("bot", "E1", "E2", "E3", "E4")) + " |"); P("|---|---|---|---|---|---|---|---|---|")
for which in "abc":
    for fam in ("ghost", "house", "both"):
        acc = collections.defaultdict(list); tr = []
        for m in MJ.ms:
            f = m["tag"]["family"]
            if fam != "both" and f != fam: continue
            for h in m["hands"]:
                for d in h["dec"]:
                    if not rules2.in_scope(d, which): continue
                    tr.append(d["p_true"])
                    for e in ("bot", "E1", "E2", "E3", "E4"):
                        v = rules2.estimate(d, e, MJ.arr[f], MJ.RT[MJ.OTHER[f]])
                        if v is not None: acc[e].append(abs(v - d["p_true"]))
        if not tr: continue
        P("| (%s) | %s | %d | %.2f | %s |" % (which, fam, len(tr), sum(tr) / len(tr), " | ".join(("%.3f (%d)" % (sum(acc[e]) / len(acc[e]), len(acc[e]))) if acc[e] else "-" for e in ("bot", "E1", "E2", "E3", "E4"))))
# ---- 2. pricing
rng = random.Random(33)
hands_dealt = {m["mid"]: m["hands_dealt"] for m in ms}
def boot(items, fam):
    by = collections.defaultdict(float); cnt = collections.defaultdict(int)
    for c, d, f in items:
        if fam and f != fam: continue
        by[c] += d; cnt[c] += 1
    keys = list(by); n = sum(cnt.values()); m = sum(by.values()) / n / 400.0; bs = []
    for _ in range(2000):
        s = [rng.choice(keys) for _ in keys]; t = sum(cnt[k] for k in s); bs.append(sum(by[k] for k in s) / t / 400.0)
    bs.sort(); return m, bs[50], bs[1949]
P("\n### Match-level price, BB/100 [95% CI over (table, seed)]; ghost = priced with tables fitted on house, house = priced with tables fitted on ghost\n")
P("| variant | touched | decisions changed /100 hands | pooled | ghost | house | share of true ceiling | bar |"); P("|---|---|---|---|---|---|---|---|")
res = {}; excl = 0
for name in MJ.VARIANTS:
    files = sorted(glob.glob(str(rdir / (name + "__*.json.gz"))))
    if not files and not (BUST / ("jobs2_%s.json" % name)).exists(): continue
    delta = {m["mid"]: 0 for m in ms}; nv = 0; mism = 0; first = json.load(open(BUST / ("first2_%s.json" % name)))
    for f in files:
        d = json.load(gzip.open(f)); mid = d["match_id"]; delta[mid] = d["final_stacks"]["hero"] - orig[mid]["final"]; fv_ = None
        for h in d["hands"]:
            for x in h["dec"]:
                if "veto" in x:
                    nv += 1
                    if fv_ is None: fv_ = (x["hid"], x["k"])
        if first.get(mid) and list(first[mid]) != list(fv_ or []): mism += 1
    items = [(m["table"] + "|" + str(m["seed"]), delta[m["mid"]], m["family"]) for m in ms]
    a = boot(items, None); g = boot(items, "ghost"); h_ = boot(items, "house"); res[name] = (a, g, h_)
    per100 = 100.0 * nv / sum(hands_dealt.values())
    ceil = res.get({"a": "a_true", "b": "b_true", "c": "c_true"}.get(name.split("_")[0], "abc_true"), res.get("abc_true"))
    cc = ("abc_true" if name.startswith("abc") else name.split("_")[0] + "_true")
    share = (a[0] / res[cc][0][0]) if cc in res and res[cc][0][0] != 0 else float("nan")
    bar = ""
    if name.startswith("abc") and not name.endswith("true"):
        bar = "PASS" if (g[0] >= 3 and g[1] > 0 and h_[0] >= 3 and h_[1] > 0) else "no"
    P("| %s | %d (first-veto mismatches %d) | %.2f | %+.2f [%+.2f, %+.2f] | %+.2f [%+.2f, %+.2f] | %+.2f [%+.2f, %+.2f] | %.0f%% | %s |" % (name, len(files), mism, per100, *a, *g, *h_, 100 * share, bar))
open(BUST / "rule2_tables.md", "w").write("\n".join(out))
