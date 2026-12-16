"""Ghost bot engine: plays like one real season-1 bot, from a profile built out of that bot's logged behaviour.

One engine, one profile file per real bot (pool/virtual/ghosts/profiles/<bot_id>.json, plus field.json for the
field-average ghost).  A bot directory is a small stub (pool/virtual/ghosts/bots/<name>/bot.py) that calls
`make_decide(profile_path)`.  Spec and results: docs/season2/notes/ghost-field-v1.md.

Decision (per action request):
  1. s9.tracker rebuilds the hand so far; s9.obs gives the situation key of the decision (the same key language the
     opponent model uses).  The profile holds, per key, action frequencies (shrunk to the field, prior weight 5).
  2. The ghost keeps a range over the 1326 hole-card combinations (s9.ghost.Range) and updates it with its own actions.
     It ranks its hand inside that range: preflop by all-in equity against three random hands (eq3 table in s9.ghost),
     postflop by `board_ctx` below (made-hand rank among all holdings plus a draw allowance; a few ms, cached per board).
  3. Layers from the top of the range: value raise, call, bluff raise (share `beta` of the raises), fold.  Check/bet keys:
     value bet, check, bluff bet.  Logistic edges of width `tau` (tau is the per-bot card dependence: small = the action
     follows the cards, large = nearly random at the key frequency).  s9.ghost.action_probs_groups does the arithmetic.
  4. Raise and bet sizes come from the bot's own size distribution for the situation family (open, re-raise preflop,
     bet flop/later, re-raise postflop; 'J' = jam), mixed with the field distribution with weight n/(n+5).
  5. With nothing to call the ghost folds with the bot's own free-check fold rate (real bots do; profile `crash`).
All randomness: random.Random(crc32(ghost id | hand id | seat | len(action_log))).  No clock, no global random.

Only legal actions are returned: check only with nothing owed, call only when owed, raise within [min_raise_to, all-in],
all_in for the whole stack.  Any internal failure returns check (nothing owed) or fold, and is counted in STATS.
"""
import json
import os
import sys
import time
import zlib
import random

_HERE = os.path.dirname(os.path.abspath(__file__))
_S2 = os.path.abspath(os.path.join(_HERE, "..", "..", ".."))
if _S2 not in sys.path:
    sys.path.insert(0, _S2)

import numpy as np                                   # noqa: E402
import eval7                                         # noqa: E402

from s9 import ghost as G                            # noqa: E402
from s9.obs import observe_hand, _order_from_ring    # noqa: E402
from s9.tracker import Tracker, _hand_num            # noqa: E402

STREETS = ("preflop", "flop", "turn", "river")
DECISION_PREFIX = ("pf_first", "pf_limped", "pf_vs_raise", "pf_own", "pf_vs_multi", "cbet_", "probe_", "rrbet_", "fb_")
SIZE_FAMILIES = ("open", "rr_pre", "bet_flop", "bet_late", "rr_post")
PRIOR_W = 5.0
FALLBACK_SIZE = {"open": 2.5, "rr_pre": 3.0, "bet_flop": 0.66, "bet_late": 0.66, "rr_post": 2.5}

STATS = {"decisions": 0, "fallback_nokey": 0, "fallback_error": 0, "tracker_ambiguous": 0, "crash_folds": 0,
         "raises": 0, "jams": 0, "max_ms": 0.0, "sum_ms": 0.0}


def is_decision_key(k):
    return k.startswith(DECISION_PREFIX)


def key_kind(k):
    """-> (kind, number of natural outcomes).  Natural outcome order: fcr fold/call/raise; cb check/bet; the BB option
    key has three natural outcomes (fold impossible) and is played as check/bet."""
    b = k.split("|", 1)[0]
    if b.startswith(("cbet_", "probe_")):
        return "cb", 2
    if b == "pf_limped_bb":
        return "cb", 3
    return "fcr", 3


# ------------------------------------------------------------------------------------------------ strength
_EC = G._EC
_CI, _CJ = G.CI, G.CJ
_CTX = {}
_CTX_ORDER = []
_CTX_MAX = 160
_STRAIGHT_MASKS = []
for _lo in range(-1, 9):                              # window of five ranks; -1 = ace low (A,2,3,4,5)
    _m = 0
    for _r in range(_lo, _lo + 5):
        _m |= 1 << (12 if _r == -1 else _r)
    _STRAIGHT_MASKS.append(_m)


def _has_straight(mask):
    for m in _STRAIGHT_MASKS:
        if mask & m == m:
            return True
    return False


def _straight_outs(mask, board_mask):
    """Ranks that would complete a straight from this rank set, not counting ranks that complete one from the board
    alone."""
    if _has_straight(mask):
        return 0
    n = 0
    for r in range(13):
        if mask >> r & 1:
            continue
        if _has_straight(mask | 1 << r) and not _has_straight(board_mask | 1 << r):
            n += 1
    return n


def board_ctx(ids):
    """Strength of every hole-card combination on this 3-5 card board as an s9.ghost.Ctx (cached per board).
    score = made-hand percentile p among all holdings (eval7 rank, ties split) plus a draw allowance
    p + (1-p)*0.8*dp, dp = chance to hit a flush or straight draw by the river (flop 1-(1-o/47)(1-o/46), turn o/46,
    river 0; o = outs: 9 per flush draw, 4 per completing rank; only for hands below a straight)."""
    key = tuple(ids)
    c = _CTX.get(key)
    if c is not None:
        return c
    valid = ~G.blocked_mask(list(ids))
    idx = np.nonzero(valid)[0]
    base = [_EC[i] for i in ids]
    ev = eval7.evaluate
    vals = np.fromiter((ev(base + [_EC[_CI[k]], _EC[_CJ[k]]]) for k in idx), dtype=np.int64, count=len(idx))
    srt = np.sort(vals)
    p = (np.searchsorted(srt, vals, "left") + np.searchsorted(srt, vals, "right")) / (2.0 * len(vals))
    s = np.zeros(G.N_COMBO)
    if len(ids) < 5:
        cat = vals >> 24
        ci, cj = _CI[idx], _CJ[idx]
        bs = [0, 0, 0, 0]
        bmask = 0
        for i in ids:
            bs[i % 4] += 1
            bmask |= 1 << (i // 4)
        outs = np.zeros(len(idx))
        for su in range(4):
            cnt = bs[su] + (ci % 4 == su) + (cj % 4 == su)
            outs += np.where((cnt == 4) & (bs[su] < 4), 9.0, 0.0)
        ri, rj = (ci // 4).tolist(), (cj // 4).tolist()
        cache = {}
        so = np.zeros(len(idx))
        for n_ in range(len(idx)):
            a, b = ri[n_], rj[n_]
            kk = (a, b) if a <= b else (b, a)
            v = cache.get(kk)
            if v is None:
                v = _straight_outs(bmask | 1 << a | 1 << b, bmask) * 4.0
                cache[kk] = v
            so[n_] = v
        o = np.minimum(outs + so, 15.0)
        o = np.where(cat >= 4, 0.0, o)
        dp = (1.0 - (1.0 - o / 47.0) * (1.0 - o / 46.0)) if len(ids) == 3 else o / 46.0
        p = p + (1.0 - p) * 0.8 * dp
    s[idx] = p
    c = G.Ctx(s, valid)
    _CTX[key] = c
    _CTX_ORDER.append(key)
    if len(_CTX_ORDER) > _CTX_MAX:
        old = _CTX_ORDER.pop(0)
        _CTX.pop(old, None)
        G.CTX_CACHE.pop((old, G.DEFAULT.samples), None)
    return c


def install_ctx(ids, params):
    """Make s9.ghost.Range.update / strength_ctx use board_ctx for this board (they look boards up in G.CTX_CACHE)."""
    if len(ids) >= 3:
        G.CTX_CACHE[(tuple(ids), int(params.samples))] = board_ctx(tuple(ids))


# ------------------------------------------------------------------------------------------------ profile
class Profile:
    def __init__(self, d, field=None):
        self.d = d
        self.id = d.get("bot_id", "field")
        self.freq = {k: list(v) for k, v in d["freq"].items()}
        self.beta = float(d.get("beta", 0.15))
        self.tau = float(d.get("tau", 0.2))
        self.crash = float(d.get("crash", [0.02, 0])[0])
        self.sizes = d.get("sizes", {})
        self.field_sizes = (field or {}).get("sizes", {})
        self.params = G.Params(beta=self.beta, tau=self.tau, floor=0.005, preflop="eq3", samples=24)

    def sample_size(self, fam, rng):
        """-> ('J', None) for a jam or ('v', value): BB multiple (open), multiple of the bet faced (re-raises), pot fraction."""
        own = self.sizes.get(fam) or {}
        fld = self.field_sizes.get(fam) or {}
        n = float(own.get("n", 0))
        use_own = n > 0 and rng.random() < n / (n + PRIOR_W)
        src = own if use_own else (fld if fld.get("n", 0) > 0 else own)
        vals = src.get("vals") or {}
        if not vals:
            return "v", FALLBACK_SIZE[fam]
        items = sorted(vals.items())
        tot = float(sum(c for _, c in items))
        r = rng.random() * tot
        acc = 0.0
        for k, c in items:
            acc += c
            if r < acc:
                return ("J", None) if k == "J" else ("v", float(k))
        k = items[-1][0]
        return ("J", None) if k == "J" else ("v", float(k))


def rec_from_view(v):
    """Abstract hand record (s9.obs) from an in-progress tracker view (s9.obs.from_tracker_view wants a finished hand)."""
    ring = list(v["players"])
    blinds = {b["bot_id"]: b["amount"] for b in v["blinds"]}
    acts = [{"bot_id": a["bot_id"], "street": STREETS.index(a["street"]), "action": a["action"], "put_in": a["put_in"],
             "pot_before": a["pot_before"], "to_call": a["to_call"], "stack_before": a["stack_before"]}
            for a in v["actions"]]
    bb = v.get("big_blind")
    bb = bb if isinstance(bb, int) and bb > 0 else (max(blinds.values()) if blinds else 100)
    return {"players": ring, "preflop_order": _order_from_ring(ring, v["sb"], v["bb"]), "sb": v["sb"], "bb": v["bb"],
            "blinds": blinds, "bb_amount": bb, "actions": acts}


# ------------------------------------------------------------------------------------------------ the bot
class GhostBot:
    def __init__(self, profile):
        self.prof = profile
        self.tracker = Tracker()
        self.hand_id = None
        self.range = None

    def _new_hand(self, hid):
        self.hand_id = hid
        self.range = G.Range(params=self.prof.params)

    def situation(self, req, view):
        """-> (my bot id, decision key or None, size family or None, big blind)."""
        me = next((p["bot_id"] for p in req["players"] if p["seat"] == req["seat_to_act"]), None)
        rec = rec_from_view(view)
        owed = int(req["amount_owed"])
        st = STREETS.index(req["street"])
        n0 = len(observe_hand(rec))
        hyp = {"bot_id": me, "street": st, "action": "fold" if owed > 0 else "check", "put_in": 0,
               "pot_before": req["pot"], "to_call": owed, "stack_before": req["your_stack"]}
        obs = observe_hand(dict(rec, actions=rec["actions"] + [hyp]))[n0:]
        key = next((k for b, k, o in obs if b == me and is_decision_key(k)), None)
        step = max(1, int(req.get("min_raise_to", 0)) - int(req.get("current_bet", 0)))
        hyp2 = dict(hyp, action="raise", put_in=owed + step)
        raw = observe_hand(dict(rec, actions=rec["actions"] + [hyp2]), raw=True)
        fam = next((b[3:] for (bt, b, o, hu, rg) in raw[n0:] if bt == me and b.startswith("sz_")), None)
        return me, key, fam, rec["bb_amount"]

    def decide(self, req):
        t0 = time.perf_counter()
        try:
            out = self._decide(req)
        except Exception:
            STATS["fallback_error"] += 1
            try:
                out = {"action": "check"} if int(req.get("amount_owed", 0)) == 0 else {"action": "fold"}
            except Exception:
                out = {"action": "fold"}
        dt = (time.perf_counter() - t0) * 1000.0
        STATS["decisions"] += 1
        STATS["sum_ms"] += dt
        STATS["max_ms"] = max(STATS["max_ms"], dt)
        return out

    def warmup(self):
        try:
            board_ctx((G.CIDX["As"], G.CIDX["Kd"], G.CIDX["7c"]))
            G.preflop_ctx("eq3")
        except Exception:
            pass

    def _decide(self, req):
        self.tracker.update(req)
        hid = req["hand_id"]
        if hid != self.hand_id:
            self._new_hand(hid)
        owed = int(req["amount_owed"])
        seat = int(req["seat_to_act"])
        rng = random.Random(zlib.crc32(("%s|%s|%d|%d" % (self.prof.id, hid, seat, len(req["action_log"]))).encode()))
        view = self.tracker.get_hand(_hand_num(hid))
        if not view or not view.get("players") or view.get("sb") is None:
            STATS["tracker_ambiguous"] += 1
            return self._simple(req, rng)
        me, key, fam, bb = self.situation(req, view)
        if owed == 0 and rng.random() < self.prof.crash:       # free-check fold: a real habit of some bots
            STATS["crash_folds"] += 1
            return {"action": "fold"}
        fr = self.prof.freq.get(key) if key else None
        if fr is None:
            STATS["fallback_nokey"] += 1
            return self._simple(req, rng)
        kind, nat = key_kind(key)
        f = np.asarray(fr, dtype=float)
        if nat == 3 and kind == "cb":
            f = f[1:3]
        f = f / f.sum() if f.sum() > 0 else np.full(len(f), 1.0 / len(f))
        board = list(req["community_cards"])
        bids = G._cards_ids(board)
        prm = self.prof.params
        hole = list(req["your_cards"])
        k = G.combo_index(hole[0], hole[1])
        self.range.add_known(board)
        install_ctx(bids, prm)
        ctx = G.strength_ctx(bids, prm)
        ug, tot = G._percentiles(ctx, self.range.w)
        if ug is None or k is None:
            return self._simple(req, rng)
        g = int(ctx.grp[k])
        st = STREETS.index(req["street"])
        pr = G.action_probs_groups(ug[g:g + 1], f, kind, prm.beta_for(st), float(prm.tau), 0.0)[:, 0]
        pr = np.clip(np.nan_to_num(pr), 0, None)
        pr = pr / pr.sum()
        o = int(min(np.searchsorted(np.cumsum(pr), rng.random(), side="right"), len(pr) - 1))
        self.range.update(o, f, kind, board, st, prm)
        aggressive = (o == 2) if kind == "fcr" else (o == 1)
        if kind == "fcr" and o == 0:
            return {"action": "fold"} if owed > 0 else {"action": "check"}
        if not aggressive:
            return {"action": "call"} if owed > 0 else {"action": "check"}
        return self._raise(req, rng, fam, bb)

    def _simple(self, req, rng):
        owed = int(req["amount_owed"])
        if owed == 0:
            return {"action": "check"}
        pot = max(1, int(req["pot"]))
        return {"action": "call"} if owed <= 0.25 * pot and rng.random() < 0.6 else {"action": "fold"}

    def _raise(self, req, rng, fam, bb):
        owed = int(req["amount_owed"])
        cap = int(req["your_stack"]) + int(req["your_bet_this_street"])
        cur = int(req["current_bet"])
        if cap <= cur:                                  # cannot raise: call (all-in) or check
            return {"action": "call"} if owed > 0 else {"action": "check"}
        mn = int(req["min_raise_to"])
        pot = int(req["pot"])
        if fam is None:
            fam = ("open" if cur <= bb else "rr_pre") if req["street"] == "preflop" else ("bet_flop" if cur == 0 else "rr_post")
        kind, v = self.prof.sample_size(fam, rng)
        STATS["raises"] += 1
        if kind == "J":
            STATS["jams"] += 1
            return {"action": "all_in"}
        if fam == "open":
            to = v * bb
        elif fam in ("rr_pre", "rr_post"):
            to = v * max(cur, bb)
        else:
            to = v * max(pot, bb)
        to = max(int(round(to)), mn)
        if to >= cap or cap < mn:
            STATS["jams"] += 1
            return {"action": "all_in"}
        return {"action": "raise", "amount": to}


def make_decide(profile_path, field_path=None):
    """Factory used by the bot stubs: returns the `decide(game_state)` function of one ghost."""
    prof_path = os.path.abspath(profile_path)
    with open(prof_path) as f:
        d = json.load(f)
    fpath = field_path or os.path.join(os.path.dirname(prof_path), "field.json")
    field = None
    if os.path.exists(fpath):
        with open(fpath) as f:
            field = json.load(f)
    bot = GhostBot(Profile(d, field))
    sdir = os.environ.get("GHOST_STATS_DIR")             # opt-in: dump STATS at exit (validation runs only)
    if sdir:
        import atexit

        def _dump():
            try:
                with open(os.path.join(sdir, "%s_%d.json" % (bot.prof.id, os.getpid())), "w") as fh:
                    json.dump(STATS, fh)
            except Exception:
                pass
        atexit.register(_dump)

    def decide(state):
        if not isinstance(state, dict):
            return {"action": "fold"}
        if state.get("type") == "warmup":
            bot.warmup()
            return {"action": "check"}
        if state.get("type") != "action_request":
            return {"action": "check"}
        return bot.decide(state)

    decide.bot = bot
    return decide
