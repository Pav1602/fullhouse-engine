"""Ghost ranges: turn an opponent's action frequencies into a weighted range over hole cards.

Hypothesis under test: a player who continues X% of the time in a situation holds roughly the best X% of its
hands, so action frequencies alone pin down ranges.

Pieces (standard library + numpy + eval7; no file or network access; public functions never raise):
  strength   preflop: fixed order of the 169 starting-hand classes (all-in equity vs 1 or vs 3 random hands, tables
             baked in below); postflop: expected strength vs a random hand on the current board (exact rank on the
             river, Monte Carlo over runouts with a fixed seed on flop and turn), for all 1326 combinations at once.
  policy     the percentile u of a hand inside the player's CURRENT range (1 = best) goes through soft thresholds.
             kind "fcr" (fold/call/raise) layers, best to worst: value raise (1-beta)*r, call c, bluff raise beta*r,
             fold f.  kind "cb" (check/bet): value bet (1-beta)*b, check 1-b, bluff bet beta*b.
             Boundary k is a logistic of width tau, centred so that over a uniform u the action frequencies equal the
             input frequencies exactly (calibrated thresholds).  floor: every action keeps probability >= floor.
  Range      1326 weights; update() multiplies by the probability the policy gives the observed action, renormalises.
  sample_action  the same policy used generatively (floor 0 by default).
  equity_vs_range, exact_equity   hero equity against a weighted range / one hand.

Combination index: pairs (i<j) of card ids, card id = 4*rank + suit, rank "23456789TJQKA", suit "shdc".
Preflop `board=()`; street 0..3 is only used to pick a per-street beta.
"""
from __future__ import annotations

import zlib
import random as _random

import numpy as np

try:
    import eval7 as _e7
except Exception:                                    # pragma: no cover
    _e7 = None

RANKS = "23456789TJQKA"
SUITS = "shdc"
CARDS = [r + s for r in RANKS for s in SUITS]
CIDX = {c: i for i, c in enumerate(CARDS)}
_PAIRS = [(i, j) for i in range(52) for j in range(i + 1, 52)]
N_COMBO = len(_PAIRS)                                # 1326
CI = np.array([p[0] for p in _PAIRS], dtype=np.int64)
CJ = np.array([p[1] for p in _PAIRS], dtype=np.int64)
_CID = {p: k for k, p in enumerate(_PAIRS)}
CARD_MASK = np.zeros((52, N_COMBO), dtype=bool)      # combos containing a card
for _c in range(52):
    CARD_MASK[_c] = (CI == _c) | (CJ == _c)
_EC = [_e7.Card(c) for c in CARDS] if _e7 else None


# ----------------------------------------------------------------------------------------------- parameters
class Params:
    """beta: share of raises/bets that are bluffs (float, or 4 floats for preflop/flop/turn/river).
    tau: width of the logistic thresholds in percentile units.  floor: minimum action probability.
    preflop: 'eq1' or 'eq3' (starting-hand order)."""

    def __init__(self, beta=0.15, tau=0.05, floor=0.005, preflop="eq1", samples=24):
        self.beta = beta
        self.tau = tau
        self.floor = floor
        self.preflop = preflop
        self.samples = samples

    def beta_for(self, street):
        b = self.beta
        if isinstance(b, (tuple, list, np.ndarray)):
            b = b[min(max(int(street), 0), len(b) - 1)]
        return float(min(max(b, 0.0), 1.0))

    def copy(self, **kw):
        d = dict(beta=self.beta, tau=self.tau, floor=self.floor, preflop=self.preflop, samples=self.samples)
        d.update(kw)
        return Params(**d)


DEFAULT = Params()                                   # overwritten by the fitted values (see bottom)


# ----------------------------------------------------------------------------------------------- cards
def cid(c):
    """card -> id 0..51 or None."""
    try:
        s = str(c)
        return CIDX.get(s[0].upper() + s[1].lower())
    except Exception:
        return None


def combo_index(c1, c2):
    a, b = cid(c1), cid(c2)
    if a is None or b is None or a == b:
        return None
    return _CID[(a, b) if a < b else (b, a)]


def _cards_ids(cards):
    out = []
    for c in cards or ():
        if isinstance(c, (int, np.integer)) and not isinstance(c, bool):
            k = int(c) if 0 <= c < 52 else None      # already a card id
        else:
            k = cid(c)
        if k is not None and k not in out:
            out.append(k)
    return out


def blocked_mask(card_ids):
    m = np.zeros(N_COMBO, dtype=bool)
    for c in card_ids:
        m |= CARD_MASK[c]
    return m


# ----------------------------------------------------------------------------------------------- preflop order
def _class_table():
    cls = {}
    n = 0
    for hi in range(13):
        for lo in range(hi + 1):
            if hi == lo:
                cls[(hi, lo, 0)] = n
                n += 1
            else:
                cls[(hi, lo, 1)] = n
                cls[(hi, lo, 0)] = n + 1
                n += 2
    arr = np.zeros(N_COMBO, dtype=np.int64)
    for k, (i, j) in enumerate(_PAIRS):
        ri, rj, si, sj = i // 4, j // 4, i % 4, j % 4
        hi, lo = max(ri, rj), min(ri, rj)
        arr[k] = cls[(hi, lo, 1 if (si == sj and ri != rj) else 0)]
    return arr, n


PF_CLASS, N_CLASS = _class_table()                   # 169 classes


def _fallback_eq():
    # crude Chen-like score; only used if the baked tables are missing
    v = np.zeros(N_CLASS)
    for k in range(N_COMBO):
        i, j = _PAIRS[k]
        ri, rj = i // 4, j // 4
        s = (ri + rj) + (12 if ri == rj else 0) + (2 if i % 4 == j % 4 else 0) - 0.3 * abs(ri - rj)
        v[PF_CLASS[k]] = s
    return v / v.max()


# --- BEGIN PF TABLES (written by tools/ghost/gen_preflop.py) ---
_PF_EQ1 = (0.50276, 0.35913, 0.32811, 0.54104, 0.36897, 0.33399, 0.38716, 0.35103, 0.57039, 0.37638, 0.34256, 0.39831, 0.35752, 0.41165, 0.38016, 0.60356, 0.37536, 0.34092, 0.39294, 0.35962, 0.41639, 0.38174, 0.43146, 0.40023, 0.63397, 0.38192, 0.34509, 0.40095, 0.36477, 0.41762, 0.38531, 0.43602, 0.40469, 0.45512, 0.42319, 0.66392, 0.40197, 0.36806, 0.41077, 0.37251, 0.42655, 0.39398, 0.44467, 0.41323, 0.46481, 0.43064, 0.48028, 0.44932, 0.69127, 0.42201, 0.394, 0.43362, 0.40189, 0.43784, 0.4026, 0.45837, 0.42958, 0.4724, 0.44017, 0.49057, 0.46049, 0.51225, 0.48052, 0.71892, 0.44649, 0.41736, 0.45577, 0.42641, 0.4681, 0.43472, 0.4727, 0.44248, 0.4861, 0.46148, 0.50277, 0.48056, 0.52214, 0.49852, 0.54027, 0.51669, 0.74967, 0.47351, 0.44417, 0.48428, 0.45398, 0.49212, 0.4626, 0.49862, 0.47202, 0.50328, 0.47923, 0.52553, 0.49811, 0.54116, 0.51494, 0.55648, 0.53443, 0.57337, 0.55078, 0.77121, 0.50058, 0.47096, 0.50828, 0.48063, 0.51643, 0.49316, 0.52803, 0.49884, 0.53747, 0.51138, 0.54155, 0.52127, 0.56057, 0.53679, 0.57833, 0.55196, 0.59665, 0.57217, 0.60156, 0.58183, 0.79988, 0.53058, 0.50543, 0.54108, 0.51441, 0.54911, 0.52354, 0.55734, 0.53371, 0.56748, 0.54309, 0.57669, 0.55558, 0.58499, 0.56094, 0.60059, 0.57844, 0.61912, 0.59864, 0.62304, 0.60575, 0.63418, 0.61498, 0.82255, 0.57346, 0.55295, 0.58325, 0.55777, 0.59078, 0.56684, 0.59905, 0.57476, 0.60203, 0.58021, 0.60923, 0.59088, 0.61896, 0.59772, 0.62639, 0.6076, 0.64474, 0.62872, 0.65512, 0.63448, 0.66265, 0.64668, 0.67217, 0.65392, 0.85276)
_PF_EQ3 = (0.21884, 0.18335, 0.14114, 0.2401, 0.18834, 0.15075, 0.20428, 0.16306, 0.26171, 0.19661, 0.15458, 0.2109, 0.17386, 0.22359, 0.18861, 0.28827, 0.18815, 0.14737, 0.20612, 0.16516, 0.22398, 0.18025, 0.23485, 0.19955, 0.31799, 0.18411, 0.1431, 0.19918, 0.15876, 0.21777, 0.17754, 0.23444, 0.19673, 0.25061, 0.21703, 0.34211, 0.1927, 0.15148, 0.19737, 0.15655, 0.2103, 0.17253, 0.23292, 0.19229, 0.24809, 0.21306, 0.26375, 0.23083, 0.37576, 0.20383, 0.16462, 0.21099, 0.17075, 0.21423, 0.17346, 0.23166, 0.19406, 0.24866, 0.21235, 0.26644, 0.22971, 0.2871, 0.25111, 0.40927, 0.2178, 0.1748, 0.22386, 0.18372, 0.22937, 0.18658, 0.23512, 0.19324, 0.24861, 0.21463, 0.27108, 0.22808, 0.28976, 0.25299, 0.30746, 0.27453, 0.45462, 0.22812, 0.18677, 0.23674, 0.19314, 0.23946, 0.1988, 0.24811, 0.20956, 0.25467, 0.21545, 0.27092, 0.23317, 0.29105, 0.25579, 0.31341, 0.27951, 0.33587, 0.3044, 0.49249, 0.24038, 0.19948, 0.25085, 0.20867, 0.25367, 0.22015, 0.26378, 0.22357, 0.27118, 0.23225, 0.27701, 0.23959, 0.2995, 0.2604, 0.3165, 0.28406, 0.34635, 0.31127, 0.35717, 0.32197, 0.53649, 0.26111, 0.2208, 0.264, 0.22926, 0.27528, 0.23657, 0.28074, 0.24294, 0.28821, 0.25243, 0.3014, 0.26041, 0.3058, 0.27075, 0.33014, 0.29379, 0.35726, 0.32333, 0.36483, 0.33676, 0.38143, 0.35192, 0.58213, 0.29492, 0.25553, 0.30387, 0.26261, 0.30876, 0.27299, 0.31586, 0.27764, 0.31332, 0.27612, 0.32184, 0.28795, 0.33438, 0.29791, 0.34556, 0.3118, 0.37273, 0.33928, 0.38069, 0.35605, 0.39993, 0.36886, 0.4077, 0.38777, 0.63743)
# --- END PF TABLES ---


def preflop_values(which="eq1"):
    t = _PF_EQ3 if which == "eq3" else _PF_EQ1
    if t is None:
        return _fallback_eq()
    return np.asarray(t, dtype=float)


# ----------------------------------------------------------------------------------------------- strength contexts
class Ctx:
    """Strength per combination plus tie groups (ascending), the unit the percentile is computed on."""
    __slots__ = ("s", "grp", "G", "valid")

    def __init__(self, s, valid):
        self.s = s
        self.valid = valid
        _, inv = np.unique(np.where(valid, s, -1.0), return_inverse=True)
        self.grp = inv.astype(np.int64)
        self.G = int(self.grp.max()) + 1


_PF_CTX = {}


def preflop_ctx(which="eq1"):
    c = _PF_CTX.get(which)
    if c is None:
        v = preflop_values(which)
        c = Ctx(v[PF_CLASS].astype(float), np.ones(N_COMBO, dtype=bool))
        _PF_CTX[which] = c
    return c


class BoardData:
    """Cached per board: strength ctx, rank matrix over sampled runouts (for equity), runout card sets."""
    __slots__ = ("board", "ctx", "R", "runouts", "ro_mask", "ctx_ok")


_BOARD_CACHE = {}
_CACHE_MAX = 96


def _seed_for(board_ids):
    return zlib.crc32(("ghost|" + ",".join(map(str, board_ids))).encode()) & 0xFFFFFFFF


def board_data(board, samples=24):
    """board: 3..5 cards.  Returns BoardData (cached).  Fixed seed from the board, so deterministic."""
    ids = tuple(_cards_ids(board))
    key = (ids, int(samples))
    bd = _BOARD_CACHE.get(key)
    if bd is not None:
        return bd
    n = len(ids)
    rest = [c for c in range(52) if c not in ids]
    need = 5 - n
    if need == 0:
        runs = [()]
    elif need == 1:
        runs = [(c,) for c in rest]
    else:
        runs = [(a, b) for ai, a in enumerate(rest) for b in rest[ai + 1:]]
    if len(runs) > samples:
        rnd = _random.Random(_seed_for(ids))
        runs = rnd.sample(runs, samples)
    S = len(runs)
    R = -np.ones((S, N_COMBO), dtype=np.int32)
    base = [_EC[c] for c in ids]
    ev = _e7.evaluate
    ro_mask = np.zeros((S, 52), dtype=bool)
    sums = np.zeros(N_COMBO)
    cnt = np.zeros(N_COMBO)
    bl_board = blocked_mask(ids)
    for si, ro in enumerate(runs):
        full = base + [_EC[c] for c in ro]
        for c in ro:
            ro_mask[si, c] = True
        ok = ~(bl_board | blocked_mask(ro)) if ro else ~bl_board
        idx = np.nonzero(ok)[0]
        ranks = np.fromiter((ev(full + [_EC[CI[k]], _EC[CJ[k]]]) for k in idx), dtype=np.int64, count=len(idx))
        R[si, idx] = ranks
        srt = np.sort(ranks)
        pct = (np.searchsorted(srt, ranks, "left") + np.searchsorted(srt, ranks, "right")) / (2.0 * len(ranks))
        sums[idx] += pct
        cnt[idx] += 1
    valid = ~bl_board
    s = np.where(cnt > 0, sums / np.maximum(cnt, 1), 0.0)
    if (cnt[valid] == 0).any():                      # combo hit by every sampled runout (cannot happen for S >= 24)
        s[valid & (cnt == 0)] = s[valid & (cnt > 0)].mean() if (valid & (cnt > 0)).any() else 0.5
    bd = BoardData()
    bd.board, bd.ctx, bd.R, bd.runouts, bd.ro_mask = ids, Ctx(s, valid), R, runs, ro_mask
    if len(_BOARD_CACHE) >= _CACHE_MAX:
        _BOARD_CACHE.pop(next(iter(_BOARD_CACHE)))
    _BOARD_CACHE[key] = bd
    return bd


CTX_CACHE = {}          # optional (board ids, samples) -> Ctx, filled by offline tools from a precomputed file


def strength_ctx(board, params=None):
    p = params or DEFAULT
    ids = _cards_ids(board)
    if len(ids) < 3:
        return preflop_ctx(p.preflop)
    c = CTX_CACHE.get((tuple(ids), int(p.samples)))
    if c is not None:
        return c
    return board_data(ids, p.samples).ctx


# ----------------------------------------------------------------------------------------------- policy
_TABLES = {}


def _softplus(x):
    return np.logaddexp(0.0, x)


def _calib_table(tau):
    t = _TABLES.get(tau)
    if t is None:
        step = max(tau / 16.0, 1e-4)
        grid = np.arange(-10 * tau - 1.0, 10 * tau + 2.0, step)
        F = tau * (_softplus((1.0 - grid) / tau) - _softplus(-grid / tau))     # decreasing in t
        t = (grid, F)
        if len(_TABLES) > 32:
            _TABLES.clear()
        _TABLES[tau] = t
    return t


def _thresholds(cum, tau):
    """cum[k] = share of the range above boundary k (nondecreasing).  -> centre t_k with E_u[sigma((u-t)/tau)] = cum."""
    grid, F = _calib_table(tau)
    c = np.clip(np.asarray(cum, dtype=float), 1e-12, 1 - 1e-12)
    return np.interp(c, F[::-1], grid[::-1])


def sanitize_freqs(freqs, k):
    try:
        f = np.asarray(freqs, dtype=float).ravel()
    except Exception:
        f = np.zeros(0)
    if f.size < k:
        f = np.concatenate([f, np.zeros(k - f.size)])
    f = np.nan_to_num(f[:k], nan=0.0, posinf=0.0, neginf=0.0)
    f = np.clip(f, 0.0, None)
    s = f.sum()
    return (f / s) if s > 0 else np.full(k, 1.0 / k)


def segment_layout(freqs, kind, beta):
    """-> (cum list of boundary shares from the top, action index of each of the len(cum)+1 segments)."""
    if kind == "cb":
        f = sanitize_freqs(freqs, 2)
        b = f[1]
        c1 = (1 - beta) * b
        c2 = 1 - beta * b
        return [c1, c2], [1, 0, 1]
    f = sanitize_freqs(freqs, 3)
    r, c = f[2], f[1]
    c1 = (1 - beta) * r
    c2 = c1 + c
    c3 = c2 + beta * r
    return [c1, c2, c3], [2, 1, 2, 0]


def action_probs_groups(ug, freqs, kind, beta, tau, floor):
    """ug: percentile per group (any shape).  -> array (K, *ug.shape) of action probabilities (floor applied)."""
    cum, seg_action = segment_layout(freqs, kind, beta)
    K = 2 if kind == "cb" else 3
    t = _thresholds(cum, tau)
    S = [np.where(cum[k] <= 1e-9, 0.0, np.where(cum[k] >= 1 - 1e-9, 1.0, 1.0 / (1.0 + np.exp(-np.clip((ug - t[k]) / tau, -50.0, 50.0)))))
         for k in range(len(cum))]
    prev = np.zeros_like(ug)
    out = np.zeros((K,) + ug.shape)
    for k in range(len(cum) + 1):
        cur = S[k] if k < len(cum) else np.ones_like(ug)
        out[seg_action[k]] += np.clip(cur - prev, 0.0, None)
        prev = cur
    out /= np.clip(out.sum(0), 1e-300, None)
    if floor > 0:
        out = floor + (1 - K * floor) * out
    return out


def _percentiles(ctx, w):
    """percentile (1 = best) of each tie group within weights w; returns (ug per group, total)."""
    Wg = np.bincount(ctx.grp, weights=w, minlength=ctx.G)
    tot = Wg.sum()
    if not (tot > 0) or not np.isfinite(tot):
        return None, 0.0
    return (np.cumsum(Wg) - 0.5 * Wg) / tot, tot


class Range:
    """Weights over the 1326 combinations."""

    def __init__(self, known=(), params=None):
        self.params = params
        self.w = np.ones(N_COMBO) / N_COMBO
        self.known = set()
        self.n_updates = 0
        self.add_known(known)

    def add_known(self, cards):
        try:
            ids = [c for c in _cards_ids(cards) if c not in self.known]
            if ids:
                self.known.update(ids)
                self.w[blocked_mask(ids)] = 0.0
                self._norm()
        except Exception:
            pass

    def _norm(self):
        s = self.w.sum()
        if not (s > 0) or not np.isfinite(s) or not np.all(np.isfinite(self.w)):
            self.w = np.where(blocked_mask(self.known), 0.0, 1.0) if self.known else np.ones(N_COMBO)
            s = self.w.sum()
        self.w = self.w / s

    def copy(self):
        r = Range(params=self.params)
        r.w = self.w.copy()
        r.known = set(self.known)
        r.n_updates = self.n_updates
        return r

    def update(self, outcome, freqs, kind="fcr", board=(), street=None, params=None):
        """Bayes step.  outcome: index into freqs (fcr: 0 fold 1 call 2 raise; cb: 0 check 1 bet).
        Returns True if applied.  Bad input leaves the range unchanged."""
        try:
            p = params or self.params or DEFAULT
            K = 2 if kind == "cb" else 3
            if isinstance(outcome, bool) or not isinstance(outcome, (int, np.integer)) or not (0 <= outcome < K):
                return False
            ids = _cards_ids(board)
            if ids:
                self.add_known(board)
            ctx = strength_ctx(ids, p)
            ug, tot = _percentiles(ctx, self.w)
            if ug is None:
                self._norm()
                ug, tot = _percentiles(ctx, self.w)
                if ug is None:
                    return False
            st = street if street is not None else (0 if len(ids) < 3 else len(ids) - 2)
            pa = action_probs_groups(ug, freqs, kind, p.beta_for(st), float(p.tau), float(p.floor))[outcome]
            self.w = self.w * pa[ctx.grp]
            self._norm()
            self.n_updates += 1
            return True
        except Exception:
            return False

    def prob(self, c1, c2):
        k = combo_index(c1, c2)
        return float(self.w[k]) if k is not None else 0.0

    def logprob(self, c1, c2, extra_known=()):
        """log of the probability of that exact hand, after zeroing extra known cards (board)."""
        try:
            k = combo_index(c1, c2)
            if k is None:
                return float("-inf")
            m = blocked_mask(_cards_ids(extra_known)) if extra_known else None
            w = self.w if m is None else np.where(m, 0.0, self.w)
            s = w.sum()
            if w[k] <= 0 or s <= 0:
                return float("-inf")
            return float(np.log(w[k] / s))
        except Exception:
            return float("-inf")


# ----------------------------------------------------------------------------------------------- generative use
def action_probs(hole, board, freqs, kind="fcr", range_=None, params=None, floor=None, street=None):
    """Probability vector over actions for a player holding `hole` inside `range_` (default: everything not blocked
    by the board).  Used for sampling.  Never raises (falls back to the input frequencies)."""
    K = 2 if kind == "cb" else 3
    try:
        p = params or DEFAULT
        ids = _cards_ids(board)
        k = combo_index(hole[0], hole[1])
        if k is None:
            return sanitize_freqs(freqs, K)
        ctx = strength_ctx(ids, p)
        w = range_.w.copy() if range_ is not None else np.ones(N_COMBO)
        if range_ is None:
            w[blocked_mask(ids)] = 0.0
        ug, tot = _percentiles(ctx, w)
        if ug is None:
            return sanitize_freqs(freqs, K)
        st = street if street is not None else (0 if len(ids) < 3 else len(ids) - 2)
        fl = 0.0 if floor is None else float(floor)
        return action_probs_groups(ug[ctx.grp[k]:ctx.grp[k] + 1], freqs, kind, p.beta_for(st), float(p.tau), fl)[:, 0]
    except Exception:
        return sanitize_freqs(freqs, K)


def sample_action(hole, board, freqs, kind="fcr", rng=None, range_=None, params=None, floor=None, street=None):
    """Sample an action index for a player holding `hole` whose range is `range_`.  Over hands drawn from that range
    the action frequencies reproduce `freqs` (floor 0)."""
    K = 2 if kind == "cb" else 3
    try:
        pr = action_probs(hole, board, freqs, kind, range_, params, floor, street)
        pr = np.clip(np.nan_to_num(pr), 0, None)
        pr = pr / pr.sum()
        r = (rng.random() if rng is not None else _random.random())
        return int(min(np.searchsorted(np.cumsum(pr), r, side="right"), K - 1))
    except Exception:
        return 0


# ----------------------------------------------------------------------------------------------- equity
def _hero_ranks(hero_ids, bd):
    base = [_EC[c] for c in bd.board] + [_EC[c] for c in hero_ids]
    ev = _e7.evaluate
    return np.array([ev(base + [_EC[c] for c in ro]) for ro in bd.runouts], dtype=np.int64)


def equity_vs_range(hero, board, weights, samples=None, params=None):
    """Hero's equity (win + half tie) against a weighted range, on a flop/turn/river board, over the sampled runouts
    (all of them on the river).  weights: Range or array of 1326.  None if undefined."""
    try:
        p = params or DEFAULT
        ids = _cards_ids(board)
        h = _cards_ids(hero)
        if len(ids) < 3 or len(h) != 2 or set(h) & set(ids):
            return None
        w = np.asarray(weights.w if isinstance(weights, Range) else weights, dtype=float)
        bd = board_data(ids, int(samples or p.samples))
        w = np.where(blocked_mask(h + ids), 0.0, w)
        hr = _hero_ranks(h, bd)
        ok_s = ~bd.ro_mask[:, h].any(1)
        if not ok_s.any():
            return None
        R = bd.R[ok_s]
        hr = hr[ok_s]
        valid = R >= 0
        win = np.where(R < hr[:, None], 1.0, np.where(R == hr[:, None], 0.5, 0.0))
        W = valid * w[None, :]
        den = W.sum()
        if not (den > 0):
            return None
        return float((win * W).sum() / den)
    except Exception:
        return None


def exact_equity(hero, villain, board):
    """Hero vs one known hand, exact over all runouts.  None on bad input."""
    try:
        ids = _cards_ids(board)
        h, v = _cards_ids(hero), _cards_ids(villain)
        if len(h) != 2 or len(v) != 2 or set(h) & set(v) or set(h + v) & set(ids) or len(ids) < 3:
            return None
        rest = [c for c in range(52) if c not in ids and c not in h and c not in v]
        need = 5 - len(ids)
        if need == 0:
            runs = [()]
        elif need == 1:
            runs = [(c,) for c in rest]
        else:
            runs = [(a, b) for ai, a in enumerate(rest) for b in rest[ai + 1:]]
        ev = _e7.evaluate
        base = [_EC[c] for c in ids]
        he, ve = [_EC[c] for c in h], [_EC[c] for c in v]
        tot = 0.0
        for ro in runs:
            full = base + [_EC[c] for c in ro]
            a, b = ev(full + he), ev(full + ve)
            tot += 1.0 if a > b else (0.5 if a == b else 0.0)
        return tot / len(runs)
    except Exception:
        return None


# --- BEGIN FITTED DEFAULTS (bench FIT, O frequencies; tools/ghost/fit.py, results/ghost/fit_bench.json) ---
DEFAULT = Params(beta=0.2, tau=0.2, floor=0.005, preflop="eq3", samples=24)
# --- END FITTED DEFAULTS ---
