"""Shared loading for the endgame / dead-seat analysis. Uses tools.real_logs.reconstruct_match unchanged on
our 44 matches and on the public sets; dedupes by match_id (ours first)."""
from __future__ import annotations
import glob, json, os, sys, pickle
from collections import Counter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tools.real_logs import reconstruct_match  # noqa: E402

OUR_IDS = ("9fa3d814", "695ec11e")
CACHE = os.path.join(ROOT, "data", "real_s1", "analysis", "_eg_cache.pkl")


def is_ours(bid):
    return bid.startswith(OUR_IDS)


def match_files():
    """[(source, path)] deduped by match_id; ours first, then public sources."""
    out, seen = [], set()
    paths = [("ours", p) for p in sorted(glob.glob(f"{ROOT}/data/real_s1/matches/*.json"))]
    paths += [(p.split("/")[-2].split("__")[0], p) for p in sorted(glob.glob(f"{ROOT}/data/real_s1/public/*/*.json"))]
    for src, p in paths:
        with open(p) as fh:
            mid = json.load(fh)["match_id"]
        if mid in seen:
            continue
        seen.add(mid)
        out.append((src, p))
    return out


def load_all(use_cache=True):
    if use_cache and os.path.exists(CACHE):
        return pickle.load(open(CACHE, "rb"))
    res = []
    for src, p in match_files():
        d = json.load(open(p))
        hands = list(reconstruct_match(p))
        fin = [h for h in hands if h.hand_num == -1]
        hands = [h for h in hands if h.hand_num != -1]
        raw_alive = {h["hand_num"]: len({a["seat"] for a in h["action_log"]}) for h in d["hands"]}
        res.append(dict(src=src, path=p, raw_alive=raw_alive, meta={k: v for k, v in d.items() if k != "hands"},
                        hands=hands, final_issues=[i for h in fin for i in h.issues],
                        nhands_file=len(d["hands"])))
    pickle.dump(res, open(CACHE, "wb"))
    return res
