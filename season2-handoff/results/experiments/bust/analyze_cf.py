"""Match-level counterfactual: per fatal hand, final score of the re-run with the cautious alternative at the crossing decision minus the original final score.
Usage: analyze_cf.py [CFDIR=cf] -> cf_tables.md.  CI = bootstrap over matches (a match can hold several sampled hands)."""
import gzip, json, sys, glob, random, math, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *
cfdir = Path(sys.argv[1]) if len(sys.argv) > 1 else BUST / "cf"
rows = {(r["mid"], r["hand"]): r for r in map(json.loads, open(BUST / "fatal.jsonl"))}
orig = {m["mid"]: m for m in map(json.loads, open(BUST / "matches.jsonl"))}
out = []
def P(s=""): out.append(s); print(s)
res = []; bad = 0
for f in sorted(glob.glob(str(cfdir / "cf_*.json.gz"))):
    d = json.load(gzip.open(f)); fo = d["mode"]["force"]; mid = d["match_id"]
    hand = int(fo["hand_id"].rsplit("_h", 1)[1]); r = rows[(mid, hand)]
    dec = [x for h in d["hands"] if h["hid"] == fo["hand_id"] for x in h["dec"] if x["k"] == fo["k"]]
    ok = bool(dec and dec[0].get("forced_expect_ok"))
    if not ok: bad += 1
    cf_final = d["final_stacks"]["hero"]; o = orig[mid]
    res.append({"mid": mid, "hand": hand, "cls": r["cls"], "typ": r["typ"], "family": r["family"], "bust": r["bust"], "delta_bb": (cf_final - o["final"]) / BB, "cf_bust": cf_final == 0, "orig_bust": o["bust"], "ok": ok, "forced": dec[0].get("forced") if dec else None,
                "p_true": r["p_true"], "need": r["need"], "table": r["table"], "seed": r["seed"], "S0_bb": r["S0_bb"]})
res = [x for x in res if x["ok"]]
P("CF re-runs %d (valid: forced decision reached with the expected action and stack: %d; invalid dropped: %d)" % (len(res) + bad, len(res), bad))
ctl = []
for f in sorted(glob.glob(str(cfdir / "ctl_*.json.gz"))):
    d = json.load(gzip.open(f)); ctl.append((d["final_stacks"]["hero"] - orig[d["match_id"]]["final"]) / BB)
P("Control re-runs (no override): %d, exactly identical final stack: %d; nonzero differences (BB): %s" % (len(ctl), sum(1 for c in ctl if c == 0), [round(c, 1) for c in ctl if c != 0]))
rng = random.Random(9)
def ci(sel):
    by = collections.defaultdict(list)
    for x in sel: by[x["mid"]].append(x["delta_bb"])
    keys = list(by); n = len(sel)
    if n == 0: return None
    m = sum(x["delta_bb"] for x in sel) / n; bs = []
    for _ in range(2000):
        s = [by[rng.choice(keys)] for _ in keys]; t = sum(len(v) for v in s)
        bs.append(sum(sum(v) for v in s) / t)
    bs.sort(); return m, bs[50], bs[1949]
def tab(key, title):
    P("\n**%s**\n" % title); P("| class | n | mean change in final score, BB [95% CI] | share of re-runs where hero busts after (orig bust share) | mean true eq | mean eq needed |"); P("|---|---|---|---|---|---|")
    g = collections.defaultdict(list)
    for x in res: g[key(x)].append(x)
    for k, v in sorted(g.items(), key=lambda kv: -len(kv[1])) + [("ALL", res)]:
        c = ci(v)
        if not c: continue
        P("| %s | %d | %+.1f [%+.1f, %+.1f] | %.0f%% (%.0f%%) | %.2f | %.2f |" % (k, len(v), c[0], c[1], c[2], 100 * sum(x["cf_bust"] for x in v) / len(v), 100 * sum(x["orig_bust"] for x in v) / len(v),
              sum(x["p_true"] for x in v) / len(v), sum(x["need"] for x in v) / len(v)))
tab(lambda x: x["cls"], "By class (street, decision type)"); tab(lambda x: x["typ"], "By decision type"); tab(lambda x: x["family"] + " " + x["typ"], "Family x type")
tab(lambda x: ("bust hand " if x["bust"] else "half-stack loss ") + x["typ"], "Bust hands vs half-stack losses")
tab(lambda x: "true eq >= needed" if x["p_true"] >= x["need"] else "true eq < needed", "By hindsight price test")
open(BUST / "cf_tables.md", "w").write("\n".join(out))
