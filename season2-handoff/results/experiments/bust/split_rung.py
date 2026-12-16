"""Split the phase-1 fatal hands (and every rule result) by whether one of the hero's own preflop rungs fired in the hand: 're-raise rung' = ev.fired or ev4.fired on a preflop decision, 'steal rung only' = evs.fired,
'none'.  -> rung_split.md.  Uses raw/ (phase 1 records, hero decisions with their debug counters)."""
import gzip, json, glob, sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *
def rung_of(h):
    rr = st = False
    for d in h["dec"]:
        if d["street"] == "preflop":
            if d["dbg"].get("ev.fired") or d["dbg"].get("ev4.fired"): rr = True
            if d["dbg"].get("evs.fired"): st = True
    return "reraise rung" if rr else ("steal rung only" if st else "none")
if __name__ == "__main__":
    fat = {(r["mid"], r["hand"]): r for r in map(json.loads, open(BUST / "fatal.jsonl"))}
    flags = {}
    for f in sorted(glob.glob(str(BUST / "raw/*.json.gz"))):
        m = json.load(gzip.open(f))
        for h in m["hands"]:
            if (m["match_id"], h["n"]) in fat: flags[(m["match_id"], h["n"])] = rung_of(h)
    json.dump({"%s|%d" % k: v for k, v in flags.items()}, open(BUST / "rung_flags_fatal.json", "w"))
    ms = [json.loads(l) for l in open(BUST / "matches.jsonl")]; N = len(ms); nb = sum(m["bust"] for m in ms)
    out = []
    def P(s=""): out.append(s); print(s)
    P("| rung in the hand | fatal /100 matches | busts /100 | share of busts | mean true eq at the crossing decision | mean bot eq (n) | mean eq needed | true < needed |"); P("|---|---|---|---|---|---|---|---|")
    for cat in ("reraise rung", "steal rung only", "none"):
        v = [r for k, r in fat.items() if flags[k] == cat]; b = [r for r in v if r["bust"]]
        pt = [r["p_true"] for r in v if r.get("p_true") is not None]; be = [r["bot_eq"] for r in v if r.get("bot_eq") is not None]; nd = [r["need"] for r in v if r.get("need") is not None]
        lt = [r["p_true"] < r["need"] for r in v if r.get("p_true") is not None]
        P("| %s | %.1f | %.1f | %.0f%% | %.2f | %.2f (%d) | %.2f | %.0f%% |" % (cat, 100 * len(v) / N, 100 * len(b) / N, 100 * len(b) / max(1, nb), sum(pt) / max(1, len(pt)), sum(be) / max(1, len(be)), len(be), sum(nd) / max(1, len(nd)), 100 * sum(lt) / max(1, len(lt))))
    P("\nBy class and rung (fatal hands, busts):\n"); P("| class | reraise rung | steal rung only | none |"); P("|---|---|---|---|")
    cls = collections.defaultdict(lambda: collections.Counter())
    for k, r in fat.items(): cls[r["cls"]][flags[k] + (" bust" if r["bust"] else "")] += 1
    for c, cn in sorted(cls.items(), key=lambda kv: -sum(kv[1].values())):
        P("| %s | %d (%d busts) | %d (%d) | %d (%d) |" % (c, cn["reraise rung"] + cn["reraise rung bust"], cn["reraise rung bust"], cn["steal rung only"] + cn["steal rung only bust"], cn["steal rung only bust"], cn["none"] + cn["none bust"], cn["none bust"]))
    open(BUST / "rung_split.md", "w").write("\n".join(out))
