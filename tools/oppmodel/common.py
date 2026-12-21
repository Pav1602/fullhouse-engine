"""Shared helpers for the opponent-model tools (offline only; uses scipy/pickle, never imported by the bot)."""
import glob, json, os, pickle, random, sys
from collections import defaultdict
import numpy as np
S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, S2)
from s9.obs import observe_hand, base_of, n_outcomes, is_aux, from_real_hand   # noqa: E402
from tools.real_logs import reconstruct_match, load_matches                      # noqa: E402

RES = os.path.join(S2, "results", "oppmodel")
SPLIT_SEED = 20261215
KMAX = 6


def load_real():
    """Real matches with hands, deduped by match_id: [{match_id, hands:[abstract records]}], sorted by id. Cached."""
    cache = os.path.join(RES, "real_records.pkl")
    if os.path.exists(cache):
        return pickle.load(open(cache, "rb"))
    files = [p for r, p in load_matches()] + sorted(glob.glob(os.path.join(S2, "data/real_s1/public/*/*.json")))
    seen, out = set(), []
    for p in files:
        d = json.load(open(p))
        if not d.get("hands") or d["match_id"] in seen:
            continue
        seen.add(d["match_id"])
        hs = []
        for h in reconstruct_match(p):
            if h.hand_num == -1:
                continue
            r = from_real_hand(h)
            if r:
                hs.append(r)
        out.append({"match_id": d["match_id"], "hands": hs})
    out.sort(key=lambda m: m["match_id"])
    os.makedirs(RES, exist_ok=True)
    pickle.dump(out, open(cache, "wb"))
    return out


def split_real(matches):
    ids = [m["match_id"] for m in matches]
    rnd = random.Random(SPLIT_SEED)
    sh = ids[:]
    rnd.shuffle(sh)
    nfit = int(round(0.7 * len(sh)))
    fit = set(sh[:nfit])
    return [m for m in matches if m["match_id"] in fit], [m for m in matches if m["match_id"] not in fit]


def load_jsonl(kind):
    return [json.loads(l) for l in open(os.path.join(RES, kind + ".jsonl"))]


def key_universe(match_lists, min_total=5):
    """Model keys with at least min_total observations over the given matches."""
    cnt = defaultdict(int)
    for ms in match_lists:
        for m in ms:
            for h in m["hands"]:
                for b, k, o in observe_hand(h):
                    cnt[k] += 1
    keys = sorted(k for k, c in cnt.items() if c >= min_total)
    return keys, {k: n_outcomes(base_of(k)) for k in keys}, cnt


def count_bots(matches, kidx, nout, only=None):
    """-> {bot: [n (S,KMAX), hands]} over all hands (aux keys included in counts)."""
    S = len(kidx)
    out = {}
    for m in matches:
        for h in m["hands"]:
            for b in h["players"]:
                if only is None or b in only:
                    out.setdefault(b, [np.zeros((S, KMAX)), 0])[1] += 1
            for b, k, o in observe_hand(h):
                i = kidx.get(k)
                if i is None or (only is not None and b not in only):
                    continue
                out[b][0][i, o] += 1
    return out
