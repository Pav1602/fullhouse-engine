"""Batch B and Batch A report. python report_b.py [seeds_max]  -> prints markdown, writes report_b.json"""
import json, sys, statistics
from collections import Counter
from arc import *

def rung_rows(recs, seeds):
    """firing and fold-rate facts from the A-arm probe rows (bench/evcollect rows): rung one (lone open) and steal"""
    d = by_seed(recs, seeds)
    ms = [r for v in d.values() for r in v.values()]
    hh = sum(hero_hands(r) for r in ms)
    steal, rr = [], []
    after100 = 0
    for r in ms:
        for x in r.get("probe", []):
            if x.get("kind") == "steal": steal.append(x)
            else:
                rr.append(x)
                if x.get("fired") and x["hand_num"] > 100 and x.get("our") not in ("fold", "call", "check"): after100 += 1
    sf = [x for x in steal if x["fired"]]
    nresp = nfold = 0
    for x in sf:
        for b, a in x.get("resp", []):
            if a is None: break
            nresp += 1; nfold += a == "fold"
            if a in ("raise", "all_in"): break
    rf = [x for x in rr if x.get("fired")]
    c, hh2, miss = counts(recs, None, seeds)
    pc = lambda k: 100.0 * c[k] / hh2 if hh2 else None
    return {"matches": len(ms), "hero_hands": hh, "missing_counter": miss,
            "rung1_fired_per100": pc("ev.fired"), "rung1_fired_rows": len(rf),
            "rung1_opener_fold_rate": (sum(1 for x in rf if x.get("opener_resp") == "fold") / len(rf)) if rf else None,
            "reraises_after_hand100_per_match": after100 / len(ms) if ms else None,
            "steal_fired_per100": pc("evs.fired"), "steal_fired_rows": len(sf),
            "steal_responder_fold_rate": nfold / nresp if nresp else None,
            "steal_all_fold_rate": (sum(1 for x in sf if x.get("all_fold")) / len(sf)) if sf else None}

def arm_vs_base(arm, base="base", scn="develop_field", seeds=None):
    a, b = load(arm, scn), load(base, scn)
    dd, n, common = diff(a, b, seeds)
    s = set(common)
    return {"diff": dd, "n_seeds": n, "A_bb": bb(a, s)[0], "B_bb": bb(b, s)[0], "bust_A": bust(a, s), "bust_B": bust(b, s),
            "rows": rung_rows(a, s), "integ_A": integrity(a), "integ_B": integrity(b)}
