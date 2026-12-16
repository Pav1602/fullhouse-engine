"""V2 (cards): strength of the hands shown at showdown, by betting line, ghost tables vs real TEST matches.

  .venv/bin/python -m tools.ghostfield.v2_analyze [--runs results/experiments/ghostfield/v1_out] [--out results/experiments/ghostfield/v2_result.json]
Strength = share of all possible two-card holdings (not blocked by the 5-card board) that the shown hand beats, ties half (= equity against a
random hand on the final board).  Line = street of the last aggression and the shown player's role in it (A made it, C called, P no chips after).
"""
import argparse, glob, json, os, sys
from collections import defaultdict
import numpy as np
import eval7
S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, S2)
from tools.ghostfield.common import load_tapes, line_of, OUT        # noqa: E402

_EC = {}
_BOARD = {}
RANKS, SUITS = "23456789TJQKA", "shdc"
ALL = [r + s for r in RANKS for s in SUITS]


def card(c):
    x = _EC.get(c)
    if x is None:
        x = _EC[c] = eval7.Card(c)
    return x


def river_pct(hole, board):
    key = tuple(sorted(board))
    arr = _BOARD.get(key)
    if arr is None:
        bs = [card(c) for c in board]
        rest = [c for c in ALL if c not in board]
        vals = []
        for i in range(len(rest)):
            ci = card(rest[i])
            for j in range(i + 1, len(rest)):
                vals.append(eval7.evaluate(bs + [ci, card(rest[j])]))
        arr = np.sort(np.array(vals))
        if len(_BOARD) > 3000:
            _BOARD.clear()
        _BOARD[key] = arr
    v = eval7.evaluate([card(c) for c in board] + [card(c) for c in hole])
    return (np.searchsorted(arr, v, "left") + np.searchsorted(arr, v, "right")) / (2.0 * len(arr))


def real_rows(matches, split="test"):
    rows = []
    for m in matches:
        if m["split"] != split:
            continue
        for h in m["hands"]:
            if len(h["hole"]) < 1 or len(h["board"]) < 5:
                continue
            rec = h["rec"]
            for b, hole in h["hole"].items():
                rows.append({"cl": m["match_id"], "line": line_of(rec, b), "p": float(river_pct(hole, h["board"])), "bot": b})
    return rows


def ghost_rows(runs):
    rows = []
    for r in runs:
        for s in r["showdowns"]:
            if len(s["board"]) < 5:
                continue
            rows.append({"cl": r["match_id"], "line": s["line"], "p": float(river_pct(s["hole"], s["board"])), "bot": s["bot"]})
    return rows


def boot_mean(rows, rng, B=1000):
    cl = defaultdict(list)
    for x in rows:
        cl[x["cl"]].append(x["p"])
    keys = list(cl)
    s = np.array([sum(cl[k]) for k in keys])
    n = np.array([len(cl[k]) for k in keys], float)
    out = []
    for _ in range(B):
        i = rng.integers(0, len(keys), len(keys))
        out.append(s[i].sum() / max(n[i].sum(), 1))
    return float(s.sum() / n.sum()), np.array(out)


def main(a):
    rng = np.random.default_rng(11)
    matches, _ = load_tapes()
    runs = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(a.runs, "v1_*.json")))]
    R, Gh = real_rows(matches), ghost_rows(runs)
    res = {"real_test_showdown_hands": len(R), "ghost_showdown_hands": len(Gh), "tables": len(runs),
           "real_test_matches": sum(1 for m in matches if m["split"] == "test")}
    nh_real = sum(len(m["hands"]) for m in matches if m["split"] == "test")
    nh_g = sum(len(r["hands"]) for r in runs)
    res["shown_per_100_hands"] = {"real_test": 100.0 * len(R) / nh_real, "ghost": 100.0 * len(Gh) / nh_g}
    lines = defaultdict(lambda: [[], []])
    for x in R:
        lines[x["line"]][0].append(x)
    for x in Gh:
        lines[x["line"]][1].append(x)
    tab = []
    for ln, (rr, gg) in sorted(lines.items(), key=lambda kv: -(len(kv[1][0]) + len(kv[1][1]))):
        if len(rr) < 25 or len(gg) < 25:
            tab.append({"line": ln, "n_real": len(rr), "n_ghost": len(gg)})
            continue
        mr, br = boot_mean(rr, rng)
        mg, bg = boot_mean(gg, rng)
        diff = bg - br
        q = lambda rows, p: float(np.percentile([x["p"] for x in rows], p))
        tab.append({"line": ln, "n_real": len(rr), "n_ghost": len(gg), "real_mean": mr, "ghost_mean": mg,
                    "diff": mg - mr, "ci": [float(np.percentile(diff, 2.5)), float(np.percentile(diff, 97.5))],
                    "real_q10_50_90": [q(rr, 10), q(rr, 50), q(rr, 90)], "ghost_q10_50_90": [q(gg, 10), q(gg, 50), q(gg, 90)]})
    res["lines"] = tab
    mr, br = boot_mean(R, rng)
    mg, bg = boot_mean(Gh, rng)
    res["overall"] = {"real_mean": mr, "ghost_mean": mg, "diff": mg - mr, "ci": [float(np.percentile(bg - br, 2.5)), float(np.percentile(bg - br, 97.5))]}
    for role in ("A", "C", "P"):
        rr = [x for x in R if x["line"].endswith("-" + role)]
        gg = [x for x in Gh if x["line"].endswith("-" + role)]
        mr, br = boot_mean(rr, rng)
        mg, bg = boot_mean(gg, rng)
        res["role_" + role] = {"n_real": len(rr), "n_ghost": len(gg), "real_mean": mr, "ghost_mean": mg, "diff": mg - mr,
                               "ci": [float(np.percentile(bg - br, 2.5)), float(np.percentile(bg - br, 97.5))]}
    json.dump(res, open(a.out, "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "lines"}, indent=1))
    for t in tab:
        if "diff" in t:
            print("%-9s n %5d/%5d real %.3f ghost %.3f diff %+.3f [%+.3f,%+.3f]" % (t["line"], t["n_real"], t["n_ghost"], t["real_mean"], t["ghost_mean"], t["diff"], t["ci"][0], t["ci"][1]))
        else:
            print("%-9s n %5d/%5d (too few)" % (t["line"], t["n_real"], t["n_ghost"]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default=os.path.join(OUT, "v1_out"))
    ap.add_argument("--out", default=os.path.join(OUT, "v2_result.json"))
    main(ap.parse_args())
