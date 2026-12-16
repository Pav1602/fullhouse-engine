"""Shared helpers for the ghost-field study: real data, per-action tape with situation keys, sizes, hand metrics.

Everything offline.  Real matches come from tools.ghost.data.load_real (110 matches, FIT/TEST exactly as s9data/types_v0.json).
"""
import glob, json, os, pickle, sys
from collections import defaultdict
S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if S2 not in sys.path:
    sys.path.insert(0, S2)
from s9.obs import observe_hand                                         # noqa: E402
from tools.ghost.data import load_real, decisions, is_decision_key       # noqa: E402

OUT = os.path.join(S2, "results", "experiments", "ghostfield")
GHOSTS = os.path.join(S2, "pool", "virtual", "ghosts")
PROFILES = os.path.join(GHOSTS, "profiles")
OUR_IDS = {"695ec11e-4f7a-4bdd-b9d5-6b4987927f48": "skantbot8", "9fa3d814-e6de-455f-ba9b-3ac87b2e185c": "IveyBot"}
BB = 100
SZ_FAMS = ("open", "rr_pre", "bet_flop", "bet_late", "rr_post")


def match_files():
    """{match_id: path} for every real match file with hands (same dedupe order as tools.ghost.data.load_real)."""
    from tools.real_logs import load_matches
    files = [p for r, p in load_matches()] + sorted(glob.glob(os.path.join(S2, "data/real_s1/public/*/*.json")))
    out = {}
    for p in files:
        d = json.load(open(p))
        if d.get("hands") and d["match_id"] not in out:
            out[d["match_id"]] = p
    return out


def bot_names():
    names = defaultdict(set)
    for mid, p in match_files().items():
        for b in json.load(open(p))["bots"]:
            if b.get("bot_name"):
                names[b["bot_id"]].add(b["bot_name"])
    return {k: sorted(v) for k, v in names.items()}


def size_events(rec):
    """Per action index: None or (family, value) for a raise/bet.  value = raise-to / BB (open), / bet faced (re-raises),
    / pot (bets), 'J' if the raise put the whole stack in.  Same family rule as s9.obs (sz_open, sz_rr_pre, sz_bet_*, sz_rr_post)."""
    out = []
    street_in = dict(rec["blinds"])
    cur_street = 0
    n_raises = 0
    bbamt = rec.get("bb_amount") or BB
    for a in rec["actions"]:
        st = a["street"]
        if st != cur_street:
            cur_street, street_in, n_raises = st, {}, 0
        b, act, put, owed = a["bot_id"], a["action"], a["put_in"], a["to_call"]
        have = street_in.get(b, 0)
        is_raise = act == "raise" or (act == "all_in" and put > owed)
        ev = None
        if is_raise:
            raise_to = have + put
            cur_before = have + owed
            jam = a["stack_before"] - put <= 0
            if st == 0:
                fam, v = ("open", raise_to / float(bbamt)) if n_raises == 0 else ("rr_pre", raise_to / float(cur_before or 1))
            elif cur_before == 0:
                fam, v = ("bet_flop" if st == 1 else "bet_late"), raise_to / float(a["pot_before"] or 1)
            else:
                fam, v = "rr_post", raise_to / float(cur_before)
            if jam:
                ev = (fam, "J")
            elif fam == "open":
                ev = (fam, "%.1f" % round(min(v, 15.0), 1))
            elif fam in ("rr_pre", "rr_post"):
                ev = (fam, "%.2f" % (round(min(v, 12.0) * 4) / 4.0))
            else:
                ev = (fam, "%.2f" % (round(min(v, 5.0) * 20) / 20.0))
            n_raises += 1
            street_in[b] = raise_to
        elif act in ("call", "check", "all_in"):
            street_in[b] = have + put
        out.append(ev)
    return out


def hand_tape(rec):
    """Per action: dict(bot, key, o, owed0, fold, size, st) for the whole hand."""
    dec = decisions(rec)
    sz = size_events(rec)
    out = []
    for a, d, s in zip(rec["actions"], dec, sz):
        out.append({"bot": a["bot_id"], "key": d[0] if d else None, "o": d[1] if d else None,
                    "owed0": a["to_call"] == 0 and not (a["action"] == "check" and a["to_call"] > 0),
                    "fold": a["action"] == "fold", "size": s, "st": a["street"]})
    return out


def _tape_match(m):
    return [{"hole": h["hole"], "board": h["board"], "tape": hand_tape(h["rec"])} for h in m["hands"]]


def load_tapes(workers=24):
    """-> (matches, tapes) with tapes[i] = per-hand tapes of matches[i].  Cached (results/experiments/ghostfield/tapes.pkl)."""
    cache = os.path.join(OUT, "tapes.pkl")
    matches = load_real()
    if os.path.exists(cache):
        return matches, pickle.load(open(cache, "rb"))
    from multiprocessing import Pool
    with Pool(workers) as pool:
        tapes = pool.map(_tape_match, matches)
    os.makedirs(OUT, exist_ok=True)
    pickle.dump(tapes, open(cache, "wb"))
    return matches, tapes


# ------------------------------------------------------------------------------------------------ hand metrics and lines
STREET_NAMES = ("pre", "flop", "turn", "river")


def invested(rec):
    inv = defaultdict(int)
    for b, a in rec["blinds"].items():
        inv[b] += a
    for a in rec["actions"]:
        inv[a["bot_id"]] += a["put_in"]
    return inv


def hand_metrics(rec, bb=BB):
    """-> dict(cpot, allin, big, inv).  cpot = contested pot (uncalled excess of the biggest investor removed);
    allin = some action put the last chips in; big = cpot >= 50 BB."""
    inv = invested(rec)
    vals = sorted(inv.values(), reverse=True)
    tot = sum(vals)
    excess = (vals[0] - vals[1]) if len(vals) > 1 else 0
    cpot = tot - excess
    allin = any(a["action"] == "all_in" or (a["put_in"] > 0 and a["stack_before"] - a["put_in"] <= 0) for a in rec["actions"])
    return {"cpot": int(cpot), "allin": bool(allin), "big": cpot >= 50 * bb, "inv": dict(inv)}


def line_of(rec, bot):
    """Betting line of a showdown player: street of the last aggression and the role in it.
    A = made it, C = put chips in after it (call), P = no chips after it (checked or already all-in).  '-' = no aggression."""
    last = None
    for i, a in enumerate(rec["actions"]):
        if a["action"] == "raise" or (a["action"] == "all_in" and a["put_in"] > a["to_call"]):
            last = i
    if last is None:
        return "none-P"
    a = rec["actions"][last]
    st = STREET_NAMES[a["street"]]
    if a["bot_id"] == bot:
        return st + "-A"
    for x in rec["actions"][last + 1:]:
        if x["bot_id"] == bot and x["put_in"] > 0:
            return st + "-C"
    return st + "-P"


# ------------------------------------------------------------------------------------------------ real hand metrics
def real_hand_rows(cache=True):
    """One row per clean real hand: match, target (400/800), n players, cpot, allin, big, won (sum of positive nets), net per bot.
    Uses tools.real_logs.reconstruct_match; hands with reconstruction issues are skipped (as everywhere in the real-data notes)."""
    path = os.path.join(OUT, "real_hand_rows.pkl")
    if cache and os.path.exists(path):
        return pickle.load(open(path, "rb"))
    from tools.real_logs import reconstruct_match
    rows = []
    for mid, p in sorted(match_files().items()):
        d = json.load(open(p))
        tgt = d["n_hands_target"]
        for h in reconstruct_match(p):
            if h.hand_num == -1 or h.issues or not h.acts or len(h.seats) < 2:
                continue
            inv = defaultdict(int)
            for a in h.acts:
                inv[a.bot_id] += a.put
            vals = sorted(inv.values(), reverse=True)
            cpot = sum(vals) - ((vals[0] - vals[1]) if len(vals) > 1 else 0)
            win = defaultdict(int)
            for w in h.winners:
                win[w["bot_id"]] += w["amount"]
            net = {s["bot_id"]: win.get(s["bot_id"], 0) - inv.get(s["bot_id"], 0) for s in h.seats}
            allin = any(a.all_in_after for a in h.acts if a.action not in ("small_blind", "big_blind"))
            rows.append({"match": mid, "target": tgt, "n": len(h.seats), "hand": h.hand_num, "cpot": int(cpot), "allin": bool(allin),
                         "big": cpot >= 50 * BB, "won": sum(v for v in net.values() if v > 0), "net": net})
    if cache:
        pickle.dump(rows, open(path, "wb"))
    return rows


def real_match_busts():
    """{match_id: (target, n bots with final stack 0)} for real matches with hands."""
    out = {}
    for mid, p in match_files().items():
        d = json.load(open(p))
        out[mid] = (d["n_hands_target"], sum(1 for b in d["bots"] if b["final_stack"] == 0), len(d["bots"]))
    return out
