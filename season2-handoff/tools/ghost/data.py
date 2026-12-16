"""Data for the ghost-range study: decision extraction, frequency sources (C, O, L), tapes.

A tape step is one decision with a situation key (s9.obs model key) for a player whose hole cards are known:
  dict(bot, street, key, kind ('fcr'|'cb'), o (outcome in the kind's index space), fC, fO, fL (frequency tuples in the
       kind's space), seen (hands of that bot already seen in the match), facing, bettor, ratio, last (last action of
       that bot on that street))
"""
import glob, gzip, json, os, pickle, random, sys
from collections import defaultdict
import numpy as np
S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, S2)
from s9.obs import observe_hand, base_of, from_real_hand           # noqa: E402
from s9.oppmodel import OppModel                                   # noqa: E402
from tools.real_logs import reconstruct_match, load_matches        # noqa: E402

RES = os.path.join(S2, "results", "ghost")
SPLIT_SEED = 20261215
SPEC = json.load(open(os.path.join(S2, "s9data", "types_v0.json")))
DECISION_PREFIX = ("pf_first", "pf_limped", "pf_vs_raise", "pf_own", "pf_vs_multi", "cbet_", "probe_", "rrbet_", "fb_")


def is_decision_key(k):
    return k.startswith(DECISION_PREFIX)


def key_kind(k):
    b = base_of(k)
    if b.startswith(("cbet_", "probe_")):
        return "cb", 2
    if b == "pf_limped_bb":
        return "cb", 3                      # natural outcomes fold/call/raise, folds impossible: map call->check
    return "fcr", 3


def decisions(rec):
    """Per action (in rec['actions'] order): (key, natural outcome) of its decision observation, or None."""
    acts = rec["actions"]
    out, prev = [], 0
    for i in range(len(acts)):
        sub = dict(rec)
        sub["actions"] = acts[:i + 1]
        obs = observe_hand(sub)
        new = obs[prev:]
        prev = len(obs)
        pick = None
        for bot, key, o in new:
            if bot == acts[i]["bot_id"] and is_decision_key(key):
                pick = (key, o)
                break
        out.append(pick)
    return out


def split_ids(ids, seed=SPLIT_SEED, frac=0.7):
    ids = sorted(ids)
    rnd = random.Random(seed)
    sh = ids[:]
    rnd.shuffle(sh)
    return set(sh[:int(round(frac * len(sh)))])


def load_bench():
    ms = []
    for f in sorted(glob.glob(os.path.join(RES, "bench", "*.json.gz"))):
        d = json.load(gzip.open(f, "rt"))
        ms.append(d)
    fit = split_ids([m["match_id"] for m in ms])
    for m in ms:
        m["split"] = "fit" if m["match_id"] in fit else "test"
    return ms


def load_real():
    """Real matches (deduped, clean hands) with revealed hole cards, split exactly as s9data/types_v0.json (FIT/TEST by match)."""
    cache = os.path.join(RES, "real_cards.pkl")
    if os.path.exists(cache):
        return pickle.load(open(cache, "rb"))
    files = [p for r, p in load_matches()] + sorted(glob.glob(os.path.join(S2, "data/real_s1/public/*/*.json")))
    seen, out = set(), []
    testids = set(SPEC["split"]["test"])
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
                hs.append({"rec": r, "hole": {b: list(c) for b, c in (h.revealed or {}).items()}, "board": list(h.board or [])})
        out.append({"match_id": d["match_id"], "ids": sorted({b for x in hs for b in x["rec"]["players"]}),
                    "types": {}, "hands": hs, "split": "test" if d["match_id"] in testids else "fit"})
    out.sort(key=lambda m: m["match_id"])
    assert {m["match_id"] for m in out if m["split"] == "test"} == testids, "real split differs from s9data"
    pickle.dump(out, open(cache, "wb"))
    return out


# ------------------------------------------------------------------------------------------------ frequencies
def _norm(c, k):
    c = np.asarray(c, float)[:k]
    return c / c.sum()


def to_policy(key, nat_freqs, nat_outcome=None):
    """natural (fold/call/raise or check/bet) frequencies/outcome -> (kind, freq tuple, outcome) in policy space."""
    kind, nat = key_kind(key)
    if key_kind(key) == ("cb", 3):                       # BB option: drop fold
        f = np.asarray(nat_freqs, float)[1:3]
        f = f / f.sum() if f.sum() > 0 else np.array([.5, .5])
        return "cb", tuple(f), (None if nat_outcome is None else nat_outcome - 1)
    return kind, tuple(_norm(nat_freqs, nat)), nat_outcome


def count_all(matches):
    """-> {key: counts array}, {(bot,key): counts array} using decision observations of all hands."""
    pop = defaultdict(lambda: np.zeros(3))
    per = defaultdict(lambda: np.zeros(3))
    for m in matches:
        for h in m["hands"]:
            rec = h["rec"]
            acts = rec["actions"]
            for a, d in zip(acts, decisions(rec)):
                if d:
                    pop[d[0]][d[1]] += 1
                    per[(a["bot_id"], d[0])][d[1]] += 1
    return pop, per


def build_tapes(matches, need_cards_only=False, log=print):
    """matches: list with 'split'. Returns tapes {match_id: {split, types, hands:[{hole, board, steps}]}} and meta."""
    fit = [m for m in matches if m["split"] == "fit"]
    # decision lists computed once per hand
    for m in matches:
        for h in m["hands"]:
            h["dec"] = decisions(h["rec"])
    def count(ms):
        pop = defaultdict(lambda: np.zeros(3))
        per = defaultdict(lambda: np.zeros(3))
        for m in ms:
            for h in m["hands"]:
                for a, d in zip(h["rec"]["actions"], h["dec"]):
                    if d:
                        pop[d[0]][d[1]] += 1
                        per[(a["bot_id"], d[0])][d[1]] += 1
        return pop, per
    popF, _ = count(fit)
    _, perA = count(matches)
    def Cfreq(key):
        kind, k = key_kind(key)
        c = popF.get(key)
        c = np.zeros(3) if c is None else c
        pr = np.full(k, 0.5)
        if key_kind(key) == ("cb", 3):
            pr = np.array([0.0, 0.5, 0.5])
        return (c[:k] + pr) / (c[:k] + pr).sum()
    Ccache = {}
    def C(key):
        if key not in Ccache:
            Ccache[key] = Cfreq(key)
        return Ccache[key]
    S0 = 3.0
    def O(bot, key):
        c = perA.get((bot, key))
        base = C(key)
        k = key_kind(key)[1]
        if c is None:
            return base
        c = c[:k]
        return (c + S0 * base) / (c.sum() + S0)
    tapes = {}
    for mi, m in enumerate(matches):
        model = OppModel(SPEC, kappa=0.0, temper=1.0)
        seen = defaultdict(int)
        hands = []
        for h in m["hands"]:
            rec = h["rec"]
            model.set_table(rec["players"])
            known = set(h["hole"])
            steps = []
            aggr = {}            # street -> last aggressor
            if known and (len(known) >= 1):
                lastidx = {}
                for i, a in enumerate(rec["actions"]):
                    lastidx[(a["bot_id"], a["street"])] = i
                for i, (a, d) in enumerate(zip(rec["actions"], h["dec"])):
                    bot, st = a["bot_id"], a["street"]
                    facing = st >= 1 and a["to_call"] > 0 and aggr.get(st) is not None
                    if d is not None and bot in known:
                        key, o = d
                        kind, fC_nat = key_kind(key)[0], C(key)
                        fO = O(bot, key)
                        p = model.predict(bot, key)
                        fL = C(key) if p is None else p
                        k_nat = len(fC_nat)
                        # natural freq vectors -> policy space
                        _, fCp, op = to_policy(key, fC_nat, o)
                        _, fOp, _ = to_policy(key, fO)
                        _, fLp, _ = to_policy(key, fL)
                        pre_pot = a["pot_before"] - a["to_call"]
                        steps.append({"i": i, "bot": bot, "street": st, "key": key, "kind": kind if kind == "fcr" else "cb",
                                      "o": op, "fC": fCp, "fO": fOp, "fL": fLp, "seen": seen[bot],
                                      "facing": bool(facing), "bettor": aggr.get(st) if facing else None,
                                      "ratio": (a["to_call"] / pre_pot) if pre_pot > 0 else 9.9,
                                      "last": lastidx[(bot, st)] == i})
                    elif bot in known:
                        steps.append({"i": i, "bot": bot, "street": st, "key": None, "kind": None, "o": None,
                                      "fC": None, "fO": None, "fL": None, "seen": seen[bot],
                                      "facing": False, "bettor": None, "ratio": 0.0, "last": lastidx[(bot, st)] == i})
                    act = a["action"]
                    if act == "all_in":
                        act = "raise" if a["put_in"] > a["to_call"] else "call"
                    if act == "raise":
                        aggr[st] = bot
                hands.append({"hole": h["hole"], "board": h["board"], "steps": steps, "hand_num": rec["hand_num"]})
            model.update_hand(rec)
            for b in rec["players"]:
                seen[b] += 1
        tapes[m["match_id"]] = {"split": m["split"], "types": m["types"], "hands": hands}
        if log and mi % 10 == 0:
            log("tape %d/%d" % (mi + 1, len(matches)))
    return tapes
