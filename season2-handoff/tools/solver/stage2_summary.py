"""Stage 2 summary: solved six-player raise/all-in game vs what our build does (probe_build.py output).
  .venv/bin/python tools/solver/stage2_summary.py   -> results/experiments/solver/stage2/SUMMARY.md"""
import json, struct, sys
from pathlib import Path
import numpy as np
S2 = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(S2 / "tools/solver"))
from hu import class_combos
W = S2 / "results/experiments/solver/stage2"; NAMES = ["UTG", "HJ", "CO", "BTN", "SB", "BB"]
nc = class_combos()
def load(S):
    nodes = {}
    for line in (W / ("nodes_S%d.txt" % S)).read_text().split("\n"):
        if not line.strip(): continue
        f = line.split(); i, pl, lv, na = map(int, f[:4]); ch = [tuple(map(int, x.split(":"))) for x in f[4:]]
        nodes[i] = dict(player=pl, level=lv, acts=[a for a, _ in ch], child=[c for _, c in ch])
    with open(W / ("strat_S%d.strat" % S), "rb") as fh:
        nt, ncl, k = struct.unpack("3i", fh.read(12)); sig = np.frombuffer(fh.read(), dtype=np.float32).reshape(nt, ncl, k)
    return nodes, sig
def share(sig, nid, a):   # combos-weighted probability of action index a
    return float((sig[nid, :, a] * nc).sum() / 1326.0)
def main():
    out = ["# Stage 2: solved six-player raise / all-in game vs our build (ev2g flags, bundle A) and its base (no EV rungs)", "",
           "Solved game: no limping, open to 2.02 BB, then fold / call / all-in only; checked-down showdown leaves (approximation). Shares are over all 1326 combos of the acting seat (not conditioned on the earlier folds).",
           "Build columns come from synthetic requests with a cold opponent model (tools/solver/probe_build.py); 'base' = flags off.", ""]
    for S in (15, 20, 25, 30):
        if not (W / ("strat_S%d.strat" % S)).exists(): continue
        nodes, sig = load(S); probe = json.load(open(W / ("build_probe_S%d.json" % S))); base = json.load(open(W / ("base_probe_S%d.json" % S)))
        out += ["## S = %d BB" % S, "", "Opening share (raise + all-in) by position", "", "| seat | solved raise | solved all-in | solved total | build A | base (no EV) |", "|---|---|---|---|---|---|"]
        nid = 0
        for p in range(5):
            nd = nodes[nid]; assert nd["player"] == p and nd["level"] == 0
            r, a = share(sig, nid, 1), share(sig, nid, 2)
            f = lambda d: d["open"][NAMES[p]].get("raise", 0) + d["open"][NAMES[p]].get("allin", 0)
            out.append("| %s | %.3f | %.3f | %.3f | %.3f | %.3f |" % (NAMES[p], r, a, r + a, f(probe), f(base)))
            open_node = nodes[nid]["child"][1]; nodes[nid]["_after_raise"] = open_node; nid = nodes[nid]["child"][0]
        # facing one open raise
        out += ["", "Facing one open raise (opener q, hero p, all between folded): fold / call / all-in shares", "",
                "| opener > hero | solved fold | solved call | solved all-in | build A fold | A call | A 3-bet | A all-in | base fold | base call | base 3-bet | base all-in |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        grp = {}
        nid = 0; chain = []
        for q in range(4):
            chain.append(nid); nid = nodes[nid]["child"][0]
        for q in range(4):
            cur = nodes[chain[q]]["child"][1]               # after the open raise
            for p in range(q + 1, 6):
                nd = nodes[cur]; assert nd["player"] == p and nd["level"] == 1, (q, p, nd)
                fo, ca, al = share(sig, cur, 0), share(sig, cur, 1), share(sig, cur, 2)
                key = "%s>%s" % (NAMES[q], NAMES[p]); pa, pb = probe["facing"][key], base["facing"][key]
                g = lambda d, k: d.get(k, 0.0)
                out.append("| %s | %.3f | %.3f | %.3f | %.3f | %.3f | %.3f | %.3f | %.3f | %.3f | %.3f | %.3f |" % (key, fo, ca, al, g(pa, "fold"), g(pa, "call"), g(pa, "raise"), g(pa, "allin"),
                                                                                                           g(pb, "fold"), g(pb, "call"), g(pb, "raise"), g(pb, "allin")))
                gk = "non-blind hero" if p < 4 else NAMES[p]
                t = grp.setdefault(gk, {"n": 0, "sf": 0.0, "sa": 0.0, "af": 0.0, "aa": 0.0, "a3": 0.0, "bf": 0.0, "ba": 0.0, "b3": 0.0}); t["n"] += 1
                t["sf"] += fo; t["sa"] += al; t["af"] += g(pa, "fold"); t["aa"] += g(pa, "allin"); t["a3"] += g(pa, "raise"); t["bf"] += g(pb, "fold"); t["ba"] += g(pb, "allin"); t["b3"] += g(pb, "raise")
                if p < 5: cur = nd["child"][0]
        out += ["", "Mean over opener/hero pairs, by the hero's seat: fold / all-in share", "", "| hero | pairs | solved fold | solved all-in | build A fold | A 3-bet | A all-in | base fold | base 3-bet | base all-in |", "|---|---|---|---|---|---|---|---|---|---|"]
        for gk, t in grp.items():
            n = t["n"]; out.append("| %s | %d | %.3f | %.3f | %.3f | %.3f | %.3f | %.3f | %.3f | %.3f |" % (gk, n, t["sf"] / n, t["sa"] / n, t["af"] / n, t["a3"] / n, t["aa"] / n, t["bf"] / n, t["b3"] / n, t["ba"] / n))
        out.append("")
    (W / "SUMMARY.md").write_text("\n".join(out) + "\n"); print("wrote", W / "SUMMARY.md")
main()
