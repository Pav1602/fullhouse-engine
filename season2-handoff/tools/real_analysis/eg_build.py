"""Build match / entry / hand-level tables shared by all questions. Run: .venv/bin/python -m tools.real_analysis.build"""
from __future__ import annotations
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from collections import Counter, defaultdict
from tools.real_analysis.eg_common import load_all, is_ours

ALLM = None


def classify(m):
    meta = m["meta"]
    nb = len(meta["bots"])
    if meta["status"] != "complete":
        return "failed"
    if nb != 6:
        return f"not_6_seat_table({nb})"
    if not m["hands"]:
        return "complete_but_empty"
    return "ok"


def build():
    R = load_all()
    excl = Counter()
    excl_detail = []
    M = []
    for m in R:
        c = classify(m)
        if c != "ok":
            excl[(m["src"], c)] += 1
            excl_detail.append((m["src"], m["meta"]["match_id"][:8], c, m["meta"]["n_hands_target"], m["nhands_file"]))
            continue
        meta = m["meta"]
        fin = {b["bot_id"]: b["final_stack"] for b in meta["bots"]}
        ra = m["raw_alive"]
        hn = sorted(ra)
        nz = sum(1 for v in fin.values() if v > 0)
        target = meta["n_hands_target"]
        last_alive = ra[hn[-1]]
        single_end = (nz == 1 and last_alive == 2)
        logged_full = (max(hn) + 1) >= target or single_end
        # normal ending: hand limit reached or a single survivor after the last logged hand
        truncated = not logged_full
        hands_ok = {}
        for h in m["hands"]:
            hands_ok[h.hand_num] = (not h.issues) and len(h.seats) == ra[h.hand_num]
        chip_tracked = (all(hands_ok.values()) and not m["final_issues"])
        M.append(dict(src=m["src"], mid=meta["match_id"], target=target, fin=fin, nz=nz, hn=hn, ra=ra,
                      nlogged=len(hn), truncated=truncated, single_end=single_end, hands=m["hands"],
                      hands_ok=hands_ok, chip_tracked=chip_tracked, meta=meta, names={b["bot_id"]: b.get("bot_name") for b in meta["bots"]},
                      final_issues=m["final_issues"]))
    return M, excl, excl_detail


if __name__ == "__main__":
    M, excl, ed = build()
    print("excluded:", dict(excl))
    for e in ed: print(e)
    print("valid", len(M), Counter((x["src"], x["target"]) for x in M))
    print("truncated", [(x["mid"][:8], x["nlogged"], x["target"], x["nz"]) for x in M if x["truncated"]])
    print("chip_tracked", sum(x["chip_tracked"] for x in M), "not:", [(x["mid"][:8], sum(not v for v in x["hands_ok"].values()), x["final_issues"][:1]) for x in M if not x["chip_tracked"]])
