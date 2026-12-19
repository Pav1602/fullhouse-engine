"""Table-history tracker: rebuilds every hand from what ONE bot is sent.

Input: the stream of `action_request` dicts delivered to a single bot.
Output: per-hand records (players, stacks, dealer, blinds, positions, every
action with raw and validated forms, showdown flag, net chips, winners).

Nothing here assumes the blind sizes, the starting stack or the table size:
blinds come from `small_blind`/`big_blind` keys when present, else from the
blind entries of this hand's `action_log` (remembered across hands); stacks come
from the request `players` list; 2..10 players are supported.

Standard library only. `update()` never raises: on an internal error it sets
`degraded = True` and carries on from the next hand.

Design (see docs/season2/notes/tracker-notes.md):
  * `match_action_log` is a sliding window of RAW replies; consecutive windows
    are aligned by longest suffix/prefix overlap, so only new entries are read.
  * A re-implementation of the engine's _validate/_put_in/aggression/street
    rules (`_Sim`) replays raw replies per hand, keyed on bot_id.
  * Start stacks: previous hand's end stacks (chain), else solved from the
    request (stack + chips put in so far, using the validated action_log).
  * Facts that cannot be known are flagged, never guessed (`ambiguous_*`).
"""

STREETS = ("preflop", "flop", "turn", "river")
_VALID = ("fold", "check", "call", "raise", "all_in")
_CAP = 200          # engine window size; only used as a sanity bound
_MAX_STUBS = 1000
_OPEN_MAX = 48


def _hand_num(hid):
    if isinstance(hid, str):
        i = hid.rfind("_h")
        if i >= 0:
            try:
                return int(hid[i + 2:])
            except ValueError:
                return None
    return None


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def position_names(n):
    """Names by offset from the dealer (offset 0 = button)."""
    if n == 2:
        return ["BTN/SB", "BB"]
    names = ["BTN", "SB", "BB"]
    r = n - 3
    if r == 1:
        names += ["UTG"]
    elif r == 2:
        names += ["UTG", "CO"]
    elif r >= 3:
        names += ["UTG"] + ["UTG+%d" % i for i in range(1, r - 2)] + ["HJ", "CO"]
    return names


# --------------------------------------------------------------------------
# Engine re-implementation
# --------------------------------------------------------------------------

class _Sim:
    def __init__(self, ids, stacks, dealer, sb_nom, bb_nom, blind_amts=None, lows=None,
                 v2=False, allin_seats=()):
        n = len(ids)
        self.v2 = v2
        self.acted = {}
        self.applied_diff = 0
        self.low = list(lows) if lows else [None] * n
        self.ids = list(ids)
        self.n = n
        self.stack = list(stacks)
        self.folded = [False] * n
        self.allin = [False] * n
        self.bet = [0] * n
        self.inv = [0] * n
        self.pot = 0
        self.cur = 0
        self.bb_nom = bb_nom
        self.min_raise = bb_nom
        self.last_aggr = bb_nom
        self.street = 0
        self.need = set()
        self.finished = False
        self.terminal = None
        self.winner = None
        self.contenders = None
        self.dealer = dealer
        self.uncertain = []
        self.broken = False
        self.count = 0
        if n == 2:
            self.sb, self.bb = dealer, (dealer + 1) % 2
        else:
            self.sb, self.bb = (dealer + 1) % n, (dealer + 2) % n
        if blind_amts is not None:
            sa, ba = blind_amts
        else:
            sa = self._cap(self.sb, sb_nom)
            ba = self._cap(self.bb, bb_nom)
        self._put(self.sb, sa)
        self._put(self.bb, ba)
        self.cur = max(self.cur, bb_nom if v2 else ba)
        self.blinds = [(self.sb, sa), (self.bb, ba)]
        for s in (self.sb, self.bb):
            if self.stack[s] == 0 or s in allin_seats:
                self.allin[s] = True
        self.need = {s for s in range(n) if self._active(s)}
        self.actor = self._utg()
        if v2:
            self._v2_start()

    def _v2_start(self):
        """2027 engine: nobody is asked when the blinds leave no decision."""
        act = [s for s in range(self.n) if self._active(s)]
        if not act or (len(act) == 1 and self.bet[act[0]] >= self.cur):
            self.street = 3
            self._showdown()
            return
        if not self._active(self.actor):
            nxt = self._next_actor(self.actor)
            if nxt is None:
                self.broken = True
                return
            self.actor = nxt

    def _can_raise(self, seat):
        stk = self.stack[seat]
        owed = self.cur - self.bet[seat]
        if stk is None:
            if not self._room(seat, owed + 1):
                self._unc("unknown_stack")
        elif stk <= owed:
            return False
        if not any(self._active(o) for o in range(self.n) if o != seat):
            return False
        if seat not in self.acted:
            return True
        return self.cur - self.acted[seat] >= self.last_aggr

    # helpers
    def _unc(self, why):
        if why not in self.uncertain:
            self.uncertain.append(why)

    def _room(self, seat, need):
        """True if the (unknown) stack is provably >= need more chips."""
        lo = self.low[seat]
        return lo is not None and lo - self.inv[seat] >= need

    def _cap(self, seat, want):
        s = self.stack[seat]
        if s is None:
            if not self._room(seat, want + 1):      # +1: not all-in afterwards
                self._unc("unknown_stack")
            return want
        return min(want, s)

    def _active(self, s):
        if self.folded[s] or self.allin[s]:
            return False
        st = self.stack[s]
        return st is None or st > 0

    def _put(self, seat, amount):
        s = self.stack[seat]
        if s is not None:
            amount = max(0, min(amount, s))
            self.stack[seat] = s - amount
        else:
            amount = max(0, amount)
        self.bet[seat] += amount
        self.inv[seat] += amount
        self.pot += amount
        if self.bet[seat] > self.cur:
            self.cur = self.bet[seat]
        return amount

    def _utg(self):
        if self.n == 2:
            return self.sb
        for off in range(1, self.n + 1):
            s = (self.bb + off) % self.n
            if self._active(s):
                return s
        return self.bb

    def _first_postflop(self):
        if self.n == 2:
            for s in (self.bb, self.sb):
                if self._active(s):
                    return s
            return None
        for off in range(1, self.n + 1):
            s = (self.dealer + off) % self.n
            if self._active(s):
                return s
        return None

    def _aggr(self, seat, size):
        if size >= self.last_aggr:
            self.last_aggr = size
            self.min_raise = size
            self.need = {s for s in range(self.n) if self._active(s) and s != seat}
        elif self.v2 and size > 0:
            self.need |= {s for s in range(self.n)
                          if self._active(s) and s != seat and self.bet[s] < self.cur}

    def _next_actor(self, frm):
        if not self.need:
            return None
        for off in range(1, self.n + 1):
            s = (frm + off) % self.n
            if s in self.need and self._active(s):
                return s
        return None

    def _end(self, kind, winner=None):
        self.finished = True
        self.terminal = kind
        self.winner = winner
        self.contenders = [s for s in range(self.n) if not self.folded[s]]

    def _showdown(self):
        c = [s for s in range(self.n) if not self.folded[s]]
        if len(c) == 1:
            self._end("uncontested", c[0])
        else:
            self._end("showdown")

    def _advance_street(self):
        self.bet = [0] * self.n
        self.cur = 0
        self.min_raise = self.bb_nom
        self.last_aggr = self.bb_nom
        self.acted = {}
        if self.street == 3:
            self._showdown()
            return
        self.street += 1
        first = self._first_postflop()
        if first is None or (self.v2 and sum(self._active(s) for s in range(self.n)) < 2):
            self.street = 3
            self._showdown()
            return
        self.need = {s for s in range(self.n) if self._active(s)}
        self.actor = first

    def _post(self, seat, force_allin=False):
        self.count += 1
        rem = [s for s in range(self.n) if not self.folded[s]]
        if len(rem) == 1:
            self._end("uncontested", rem[0])
            return
        nxt = self._next_actor(seat)
        if nxt is not None:
            self.actor = nxt
            return
        self._advance_street()

    def _effect(self, seat, act, amt, force_allin=False, explicit=False):
        before = self.cur
        self.need.discard(seat)
        if act == "fold":
            self.folded[seat] = True
        elif act == "call":
            owed = self.cur - self.bet[seat]
            self._put(seat, owed)
            if self.stack[seat] == 0 or force_allin:
                self.allin[seat] = True
        elif act == "raise":
            prev = self.cur
            self._put(seat, amt - self.bet[seat])
            if self.stack[seat] == 0:
                self.allin[seat] = True
            self._aggr(seat, self.cur - prev)
        elif act == "all_in":
            prev = self.cur
            if explicit:
                self._put(seat, amt - self.bet[seat])
            else:
                self._put(seat, self.stack[seat])
            self.allin[seat] = True
            self._aggr(seat, self.cur - prev)
        self.acted[seat] = max(before, self.bet[seat])

    def _record(self, seat, pot0, owed, stk, raw_a, raw_amt, v, amt_int):
        name = str(raw_a)
        name = name.lower().strip()
        mism = name != v[0] or (v[0] == "raise" and amt_int != v[1])
        return {
            "bot_id": self.ids[seat], "seat": seat,
            "street": STREETS[self._street_before],
            "raw_action": raw_a, "raw_amount": raw_amt,
            "action": v[0], "amount": v[1],
            "put_in": self.pot - pot0, "pot_before": pot0,
            "to_call": owed, "stack_before": stk,
            "players_in": self._in_before,
            "free_check_fold": v[0] == "fold" and owed == 0,
            "raw_mismatch": None if self.v2 else mism,
        }

    def step(self, raw_a, raw_amt):
        """Apply a RAW reply for the current actor with the engine's rules."""
        if self.finished or self.broken:
            return None
        seat = self.actor
        pot0 = self.pot
        owed = self.cur - self.bet[seat]
        stk = self.stack[seat]
        self._street_before = self.street
        self._in_before = tuple(self.ids[s] for s in range(self.n) if not self.folded[s])
        name = str(raw_a)
        name = name.lower().strip()
        try:
            amt = int(raw_amt or 0)
        except (TypeError, ValueError, OverflowError):
            amt = 0
        if name not in _VALID:
            v = ("fold", 0)
        elif name == "fold":
            v = ("fold", amt)       # engine returns Action(seat, act, amount) for fold
        elif name in ("check", "call"):
            if owed == 0:
                v = ("check", 0)
            else:
                v = ("call", owed)
                if stk is None and not self._room(seat, owed + 1):
                    self._unc("unknown_stack")
        elif self.v2 and stk is None:
            v = (name, amt)          # log holds the applied action: trust it
        elif self.v2 and not self._can_raise(seat):
            if owed == 0:
                v = ("check", 0)
            elif stk <= owed:
                v = ("all_in", stk + self.bet[seat])
            else:
                v = ("call", owed)
        elif name == "raise":
            a = max(amt, self.cur + self.min_raise)
            if stk is None:
                if not self._room(seat, a - self.bet[seat] + 1):
                    self._unc("unknown_stack")
                v = ("raise", a)
            elif a - self.bet[seat] >= stk:
                v = ("all_in", stk + self.bet[seat])
            else:
                v = ("raise", a)
        else:
            if stk is None:
                self.broken = True
                self._unc("unknown_stack_all_in")
                return None
            v = ("all_in", stk + self.bet[seat])
        if self.v2 and stk is not None and (
                v[0] != name or (v[0] in ("raise", "all_in", "call") and v[1] != amt)):
            self.applied_diff += 1
        self._effect(seat, v[0], v[1], explicit=(stk is None and v[0] == "all_in"))
        rec = self._record(seat, pot0, owed, stk, raw_a, raw_amt, v, amt)
        self._post(seat)
        return rec

    def step_validated(self, act, amt, makes_allin):
        """V mode: apply an already-validated action_log entry (stacks unknown)."""
        if self.finished or self.broken:
            return None
        seat = self.actor
        self._effect(seat, act, amt, force_allin=makes_allin, explicit=True)
        self._post(seat)
        return seat


# --------------------------------------------------------------------------
# Per-hand record
# --------------------------------------------------------------------------

class _Rec:
    def __init__(self, h):
        self.h = h
        self.hand_id = None
        self.ids = None
        self.ids_cert = True
        self.S = {}
        self.net = {}
        self.dealer = None
        self.sim = None
        self.raw = []
        self.fed = 0
        self.actions = []
        self.finished = False
        self.has_req = False
        self.nreq = 0
        self.flags = []
        self.self_fail = []
        self.stub = False
        self.al_checked = 0
        self.sb_nom = None
        self.bb_nom = None
        self.retired = False
        self.partial_start = False
        self.low = {}
        self.gap = False

    def flag(self, f):
        if f not in self.flags:
            self.flags.append(f)


class _Ctx:
    pass


# --------------------------------------------------------------------------
# Tracker
# --------------------------------------------------------------------------

class Tracker:
    def __init__(self):
        self.degraded = False
        self.errors = []
        self.stats = {"updates": 0, "ignored": 0, "errors": 0, "lost_windows": 0}
        self._recs = {}
        self._last = None
        self._prev_log = None
        self._open = []
        self._sb = None
        self._bb = None
        self._total = None
        self._first_window = True
        self._v2 = False
        self.reanchor = False        # live.py sets it from the build flag `reanchor`: chained start stacks that disagree with the request are replaced by the request's
        self._reanchored = False
        self.rebase = False          # live.py sets it from the build flag `newmatch`: a hand number behind the latest one starts the tracker over instead of raising
        self.rebased = 0
        self._lost_now = False
        self._new_gap = []

    # ---------------- public ----------------

    def update(self, request):
        try:
            self._update(request)
        except Exception as e:  # never raise
            self.degraded = True
            self.stats["errors"] += 1
            if len(self.errors) < 20:
                self.errors.append(repr(e))
            try:
                rec = self._recs.get(self._last)
                if rec is not None:
                    rec.flag("internal_error")
                    rec.broken_internal = True
                mal = request.get("match_action_log") if isinstance(request, dict) else None
                self._prev_log = list(mal) if isinstance(mal, list) else None
            except Exception:
                self._prev_log = None

    def hand_numbers(self):
        return sorted(self._recs)

    def get_hand(self, h):
        rec = self._recs.get(h)
        return None if rec is None else self._view(rec)

    # ---------------- ingestion ----------------

    @staticmethod
    def _norm(e):
        a = e.get("amount")
        if isinstance(a, float) and a != a:
            a = "nan"
        return (e.get("hand_num"), e.get("seat"), e.get("bot_id"),
                repr(e.get("action")), repr(a))

    def _align(self, mal):
        prev = self._prev_log
        ln = len(mal)
        if prev is None:
            new = mal
        else:
            lp = len(prev)
            top = min(lp, ln)
            found = None
            if top:
                first = mal[0]
                for m in range(top, 0, -1):
                    if first == prev[lp - m] and mal[:m] == prev[lp - m:]:
                        found = m
                        break
                if found is None:
                    pk = [self._norm(e) if isinstance(e, dict) else None for e in prev]
                    nk = [self._norm(e) if isinstance(e, dict) else None for e in mal]
                    for m in range(top, 0, -1):
                        if nk[:m] == pk[lp - m:]:
                            found = m
                            break
            self._lost_now = False
            if found is None:
                found = 0
                if lp:
                    self.stats["lost_windows"] += 1
                    self._lost_now = True
            new = mal[found:]
            self._weak = 0 < found <= 8 and ln >= _CAP
        self._prev_log = list(mal)
        return new

    def _rebase(self):
        """newmatch: the hand number went behind the latest one (a second match, or a poisoned number before): forget the hands held, keep the counters, read this window as a first one."""
        self._recs = {}
        self._last = None
        self._prev_log = None
        self._open = []
        self._total = None
        self._first_window = True
        self._new_gap = []
        self.rebased += 1

    def _rec_for(self, hn):
        rec = self._recs.get(hn)
        if rec is not None:
            return rec
        if self._last is not None:
            if hn < self._last:
                return None
            gap = hn - self._last - 1
            if 0 < gap <= _MAX_STUBS:
                for g in range(self._last + 1, hn):
                    st = _Rec(g)
                    if self._v2 and not self._lost_now:
                        st.gap = True        # 2027: a hand can end with no action at all
                        self._new_gap.append(g)
                    else:
                        st.stub = True
                        st.flag("entries_lost")
                    self._recs[g] = st
                    self._open.append(g)
            elif gap > _MAX_STUBS:
                pass
        rec = _Rec(hn)
        self._recs[hn] = rec
        self._open.append(hn)
        self._last = hn
        return rec

    def _update(self, req):
        if not isinstance(req, dict) or req.get("type") != "action_request":
            self.stats["ignored"] += 1
            return
        players = req.get("players")
        if not isinstance(players, list) or not players:
            self.stats["ignored"] += 1
            return
        self.stats["updates"] += 1
        if self.rebase and self._last is not None:
            hn = _hand_num(req.get("hand_id"))
            if hn is not None and hn < self._last:
                self._rebase()
        mal = req.get("match_action_log")
        if not isinstance(mal, list):
            mal = []
        al = req.get("action_log")
        if not isinstance(al, list):
            al = []

        pl = []
        for p in players:
            if not isinstance(p, dict) or not isinstance(p.get("bot_id"), str):
                raise ValueError("bad players entry")
            pl.append(p)
        ids = [p["bot_id"] for p in pl]

        if "can_raise" in req or "small_blind" in req or "big_blind" in req:
            self._v2 = True
        self._new_gap = []
        self._weak = False
        first_ever = self._prev_log is None
        new = self._align(mal)
        parsed = []
        for e in new:
            if not isinstance(e, dict):
                continue
            h, bid = e.get("hand_num"), e.get("bot_id")
            if not _is_int(h) or not isinstance(bid, str):
                continue
            parsed.append((h, e.get("seat"), bid, e.get("action"), e.get("amount")))

        nal = len(al) - 2 if len(al) >= 2 else 0
        h_cur = _hand_num(req.get("hand_id"))
        if h_cur is None:
            if parsed:
                lh = parsed[-1][0]
                h_cur = lh if nal > 0 else lh + 1
            elif self._last is not None:
                h_cur = self._last if nal > 0 else self._last + 1
            else:
                h_cur = 0

        ctx = _Ctx()
        ctx.h_cur = h_cur
        ctx.ids = ids
        ctx.idset = set(ids)
        ctx.parsed = parsed
        ctx.req = req
        ctx.pl = pl
        ctx.al = al
        sbk, bbk = req.get("small_blind"), req.get("big_blind")
        if _is_int(sbk) and _is_int(bbk) and 0 < sbk <= bbk:
            self._sb, self._bb = sbk, bbk
            ctx.blinds_cert = True
        else:
            ctx.blinds_cert = False
            self._learn_blinds(al)

        touched = []
        seen = set()
        for (h, seat, bid, a, amt) in parsed:
            if h > h_cur:
                continue
            rec = self._rec_for(h)
            if rec is None:
                continue
            if first_ever and self._first_window and not seen and len(mal) >= _CAP:
                rec.partial_start = True
            rec.raw.append((seat, bid, a, amt))
            if h not in seen:
                seen.add(h)
                touched.append(h)
        self._first_window = False
        cur = self._rec_for(h_cur)
        if cur is None:
            raise ValueError("hand number went backwards")
        if h_cur not in seen:
            touched.append(h_cur)
        cur.has_req = True
        cur.nreq += 1
        cur.hand_id = req.get("hand_id")
        if self._weak:
            cur.flag("weak_alignment")
        touched.extend(g for g in self._new_gap if g not in seen and g != h_cur)
        touched.sort()
        for hn in touched:
            rec = self._recs[hn]
            self._start(rec, ctx)
            self._advance(rec)
        self._verify(cur, ctx)
        self._propagate()
        self._trim()

    def _learn_blinds(self, al):
        try:
            if len(al) >= 2 and al[0].get("action") == "small_blind" \
                    and al[1].get("action") == "big_blind":
                a, b = al[0].get("amount"), al[1].get("amount")
                if _is_int(a) and _is_int(b):
                    self._sb = a if self._sb is None else max(self._sb, a)
                    self._bb = b if self._bb is None else max(self._bb, b)
        except Exception:
            pass

    # ---------------- starting a hand ----------------

    def _E(self, prev, p):
        s, n = prev.S.get(p), prev.net.get(p)
        if s is None or n is None:
            return None
        return s + n

    def _later_ids(self, ctx, h):
        out = set(ctx.idset)
        for (hh, _s, bid, _a, _m) in ctx.parsed:
            if hh >= h:
                out.add(bid)
        return out

    def _start(self, rec, ctx):
        if rec.sim is not None or rec.stub:
            return
        h = rec.h
        is_cur = h == ctx.h_cur
        prev = self._recs.get(h - 1)
        chain_ok = prev is not None and prev.ids is not None and prev.finished \
            and not prev.stub
        if is_cur:
            ids = list(ctx.ids)
            cert = True
        elif chain_ok:
            ids, cert = [], True
            later = None
            for p in prev.ids:
                e = self._E(prev, p)
                if e is not None:
                    if e > 0:
                        ids.append(p)
                    continue
                s = prev.S.get(p)
                inv = prev.sim.inv[prev.ids.index(p)]
                if s is not None and s - inv > 0:
                    ids.append(p)
                    continue
                if later is None:
                    later = self._later_ids(ctx, h)
                ids.append(p)
                if p not in later:
                    cert = False
        else:
            later = self._later_ids(ctx, h)
            ids = [p for p in ctx.ids] + [p for p in sorted(later) if p not in ctx.idset]
            cert = h == 0 and len(later) == len(ctx.idset)
        if not cert:
            rec.flag("membership_uncertain")
        rec.ids = ids
        rec.ids_cert = cert
        n = len(ids)
        if n < 2:
            rec.flag("bad_players")
            rec.stub = True
            return
        rec.dealer = rec.h % n
        S = {p: None for p in ids}
        if chain_ok:
            for p in ids:
                S[p] = self._E(prev, p)
        sb_nom, bb_nom = self._sb, self._bb
        if bb_nom is None:
            rec.flag("blinds_unknown")
            rec.stub = True
            return
        rec.sb_nom, rec.bb_nom = sb_nom, bb_nom
        broken = False
        if is_cur:
            solved = self._solve_v(rec, ctx)
            if solved is not None:
                for p, v in solved.items():
                    if v is None:
                        continue
                    if S.get(p) is not None and S[p] != v:
                        if self.reanchor:
                            broken = True       # stacks did not carry over: the request is the truth for this hand
                        else:
                            rec.self_fail_add("chain_vs_request:%s" % p, self)
                    S[p] = v
                if broken:
                    for p, v in solved.items():
                        if v is None:
                            S[p] = None         # a chained value is no better than a guess once the chain is shown wrong
                    chain_ok = False            # no carried-over lows either (rec.low below)
                    self._reanchored = True
        rec.S = S
        if rec.h == 0 and all(v is not None for v in S.values()) and rec.ids_cert \
                and self._total is None:
            self._total = sum(S.values())
        rec.low = {}
        if chain_ok:
            for p in ids:
                if S[p] is None:
                    sp = prev.S.get(p)
                    if sp is not None:
                        rec.low[p] = sp - prev.sim.inv[prev.ids.index(p)]
        self._make_sim(rec)

    def _make_sim(self, rec):
        stacks = [rec.S.get(p) for p in rec.ids]
        lows = [rec.low.get(p) for p in rec.ids]
        rec.sim = _Sim(rec.ids, stacks, rec.dealer, rec.sb_nom, rec.bb_nom, lows=lows,
                       v2=self._v2)
        rec.fed = 0
        rec.actions = []
        rec.finished = False
        rec.net = {}
        rec.al_checked = 0

    def _solve_v(self, rec, ctx):
        """Start stacks from this request: stack now + chips put in so far."""
        al, pl = ctx.al, ctx.pl
        try:
            if len(al) < 2 or al[0].get("action") != "small_blind" \
                    or al[1].get("action") != "big_blind":
                return None
            ba = (al[0].get("amount"), al[1].get("amount"))
            if not (_is_int(ba[0]) and _is_int(ba[1])):
                return None
            ids = rec.ids
            n = len(ids)
            flags = {p["bot_id"]: bool(p.get("is_all_in")) for p in pl}
            ent = al[2:]
            if n == 2:
                bseats = (rec.dealer, (rec.dealer + 1) % 2)
            else:
                bseats = ((rec.dealer + 1) % n, (rec.dealer + 2) % n)
            acting = {e.get("seat") for e in ent if isinstance(e, dict)}
            noms = (rec.sb_nom, rec.bb_nom)
            hint = {bs for bs, a, nom in zip(bseats, ba, noms)
                    if a < nom or (flags.get(ids[bs]) and bs not in acting)}
            sim = _Sim(ids, [None] * n, rec.dealer, rec.sb_nom, rec.bb_nom, blind_amts=ba,
                       v2=self._v2, allin_seats=hint)
            if (al[0].get("seat"), al[1].get("seat")) != (sim.sb, sim.bb):
                rec.self_fail_add("blind_seats", self)
                return None
            last = {}
            for i, e in enumerate(ent):
                last[e.get("seat")] = i
            cands = []
            for i, e in enumerate(ent):
                seat = e.get("seat")
                if sim.finished or seat != sim.actor:
                    rec.self_fail_add("v_actor", self)
                    return None
                act, amt = e.get("action"), e.get("amount")
                if act not in _VALID or not _is_int(amt):
                    return None
                allin = act == "all_in" or (act == "call" and flags.get(ids[seat])
                                            and last[seat] == i)
                sim.step_validated(act, amt, bool(allin))
                if act == "call" and allin:
                    cands.append((seat, sim.inv[seat]))   # upper bound on total put in
            res = {}
            candset = {c[0] for c in cands}
            for s, p in enumerate(ids):
                x = None
                for q in pl:
                    if q["bot_id"] == p:
                        x = q.get("stack")
                if not _is_int(x):
                    res[p] = None
                    continue
                res[p] = None if s in candset else x + sim.inv[s]
            if len(cands) == 1:
                s = cands[0][0]
                pot = ctx.req.get("pot")
                if _is_int(pot):
                    known = sum(sim.inv[t] for t in range(len(ids)) if t != s)
                    paid = pot - known
                    if 0 < paid <= cands[0][1]:
                        res[ids[s]] = paid
            return res
        except Exception:
            return None

    # ---------------- replay ----------------

    def _advance(self, rec):
        sim = rec.sim
        if sim is None:
            return
        raw = rec.raw
        while rec.fed < len(raw):
            if sim.finished:
                rec.self_fail_add("extra_entries", self)
                rec.fed = len(raw)
                break
            if sim.broken:
                break
            seat, bid, a, amt = raw[rec.fed]
            if sim.ids[sim.actor] != bid:
                if rec.partial_start or rec.has_flag("entries_lost") \
                        or rec.has_flag("membership_uncertain") or rec.has_flag("weak_alignment") \
                        or sim.uncertain:
                    rec.flag("entries_lost")
                else:
                    rec.self_fail_add("actor_mismatch", self)
                    rec.flag("entries_lost")
                sim.broken = True
                break
            if seat != sim.actor:
                if rec.flags or sim.uncertain or rec.partial_start:
                    rec.flag("seat_mismatch_legit")
                else:
                    rec.self_fail_add("seat_mismatch", self)
            nd = sim.applied_diff
            act = sim.step(a, amt)
            if sim.applied_diff != nd and not (rec.flags or sim.uncertain):
                rec.self_fail_add("applied_mismatch", self)
            rec.fed += 1
            if act is None:
                break
            rec.actions.append(act)
        if sim.finished and not rec.finished:
            self._finish(rec)

    def _finish(self, rec):
        sim = rec.sim
        rec.finished = True
        rec.net = {}
        if sim.uncertain:
            return
        ids = rec.ids
        if sim.terminal == "uncontested":
            for s, p in enumerate(ids):
                rec.net[p] = -sim.inv[s] + (sim.pot if s == sim.winner else 0)
        else:
            cont = set(sim.contenders)
            for s, p in enumerate(ids):
                rec.net[p] = None if s in cont else -sim.inv[s]

    # ---------------- verification against the request ----------------

    def _verify(self, rec, ctx):
        sim = rec.sim
        if sim is None or rec.stub or "entries_lost" in rec.flags \
                or "internal_error" in rec.flags or sim.uncertain:
            return
        req, al, pl = ctx.req, ctx.al, ctx.pl
        k = len(al) - 2
        if k != sim.count:
            rec.self_fail_add("action_count", self)
            return
        try:
            if (al[0].get("seat"), al[1].get("seat")) != (sim.sb, sim.bb):
                rec.self_fail_add("blind_seats", self)
            for i in range(rec.al_checked, k):
                e, a = al[i + 2], rec.actions[i]
                if (e.get("seat"), e.get("action"), e.get("amount")) != \
                        (a["seat"], a["action"], a["amount"]):
                    rec.self_fail_add("validated_action", self)
            rec.al_checked = k
            if sim.finished:
                rec.self_fail_add("finished_but_request", self)
                return
            sa = req.get("seat_to_act")
            if not (_is_int(sa) and 0 <= sa < len(pl)) or pl[sa]["bot_id"] != sim.ids[sim.actor]:
                rec.self_fail_add("actor", self)
            if req.get("pot") != sim.pot:
                rec.self_fail_add("pot", self)
            if req.get("current_bet") != sim.cur:
                rec.self_fail_add("current_bet", self)
            if req.get("min_raise_to") != sim.cur + sim.min_raise:
                rec.self_fail_add("min_raise_to", self)
            if req.get("amount_owed") != max(0, sim.cur - sim.bet[sim.actor]):
                rec.self_fail_add("amount_owed", self)
            cr = req.get("can_raise")
            if cr is not None and bool(cr) != sim._can_raise(sim.actor):
                rec.self_fail_add("can_raise", self)
            for s, p in enumerate(pl):
                if p["bot_id"] != sim.ids[s]:
                    rec.self_fail_add("player_order", self)
                    continue
                if sim.stack[s] is not None and p.get("stack") != sim.stack[s]:
                    rec.self_fail_add("stack", self)
                if p.get("bet_this_street") != sim.bet[s]:
                    rec.self_fail_add("bet_this_street", self)
                if bool(p.get("is_folded")) != sim.folded[s]:
                    rec.self_fail_add("folded", self)
                if bool(p.get("is_all_in")) != sim.allin[s]:
                    rec.self_fail_add("all_in_flag", self)
        except Exception:
            rec.self_fail_add("verify_exception", self)

    # ---------------- cross-hand propagation ----------------

    def _propagate(self):
        recs = self._recs
        for _ in range(3):
            changed = False
            for hn in list(self._open):
                a = recs.get(hn)
                if a is None or a.sim is None or a.ids is None:
                    continue
                if self._conserve(a):
                    changed = True
                b = recs.get(hn + 1)
                if a.finished and b is not None and b.ids is not None and b.sim is not None \
                        and b.ids_cert and a.ids_cert:
                    if self._relate(a, b):
                        changed = True
                if a.sim.uncertain and a.finished is not None \
                        and all(a.S.get(p) is not None for p in a.ids):
                    self._make_sim(a)
                    self._advance(a)
                    changed = True
            if not changed:
                break
        self._open = [h for h in self._open if not self._closed(recs[h])]

    def _conserve(self, a):
        if self._total is None or not a.ids_cert:
            return False
        unk = [p for p in a.ids if a.S.get(p) is None]
        if len(unk) == 1:
            a.S[unk[0]] = self._total - sum(a.S[p] for p in a.ids if p != unk[0])
            return True
        return False

    def _relate(self, a, b):
        ch = False
        ids_b = set(b.ids)
        for p in a.ids:
            sa, nt = a.S.get(p), a.net.get(p)
            sb = b.S.get(p) if p in ids_b else 0
            if sa is not None and nt is not None and sb is None:
                b.S[p] = sa + nt
                ch = True
            elif sb is not None and nt is not None and sa is None:
                a.S[p] = sb - nt
                ch = True
            elif sa is not None and sb is not None and nt is None and not a.sim.uncertain:
                a.net[p] = sb - sa
                ch = True
        unk = [p for p in a.ids if a.net.get(p) is None]
        if len(unk) == 1 and a.net and not a.sim.uncertain:
            a.net[unk[0]] = -sum(v for v in a.net.values() if v is not None)
            ch = True
        return ch

    def _closed(self, rec):
        if rec.stub or rec.retired:
            return True
        if rec.sim is None:
            return False
        if "entries_lost" in rec.flags or rec.sim.broken:
            return self._last is not None and self._last - rec.h > 2
        return (rec.finished and not rec.sim.uncertain
                and all(rec.S.get(p) is not None for p in rec.ids)
                and all(rec.net.get(p) is not None for p in rec.ids))

    def _trim(self):
        if len(self._open) > _OPEN_MAX:
            drop = self._open[:-_OPEN_MAX]
            for h in drop:
                self._recs[h].retired = True
            self._open = self._open[-_OPEN_MAX:]

    # ---------------- views ----------------

    def _view(self, rec):
        sim = rec.sim
        areasons = list(rec.flags)
        if rec.stub and "entries_lost" not in areasons and "blinds_unknown" not in areasons \
                and "bad_players" not in areasons:
            areasons.append("unobserved")
        if sim is not None:
            for r in sim.uncertain:
                if r not in areasons:
                    areasons.append(r)
        complete = bool(rec.finished and not rec.stub)
        aamb = bool(areasons)
        rreasons = []
        if not complete:
            rreasons.append("incomplete")
        net = {}
        winners = None
        if rec.ids is not None:
            for p in rec.ids:
                net[p] = rec.net.get(p)
        if complete and not aamb:
            if any(v is None for v in net.values()):
                rreasons.append("result_unresolved")
            else:
                winners = []
                for s, p in enumerate(rec.ids):
                    if net[p] + sim.inv[s] > 0:
                        winners.append(p)
        ramb = aamb or bool(rreasons)
        out = {
            "hand_num": rec.h, "hand_id": rec.hand_id, "has_request": rec.has_req,
            "players": list(rec.ids) if rec.ids else None,
            "start_stacks": dict(rec.S) if rec.ids else None,
            "complete": complete,
            "ambiguous_actions": aamb, "ambiguous_results": ramb,
            "ambiguous": ramb, "reasons": areasons + rreasons,
            "self_check_failures": list(rec.self_fail),
            "net": net, "winners": winners,
        }
        if sim is not None:
            n = sim.n
            names = position_names(n)
            out.update({
                "dealer_seat": sim.dealer, "dealer": rec.ids[sim.dealer],
                "sb": rec.ids[sim.sb], "bb": rec.ids[sim.bb],
                "blinds": [{"bot_id": rec.ids[s], "amount": a} for s, a in sim.blinds],
                "big_blind": rec.bb_nom,        # nominal big blind (request key, or learned from earlier hands)
                "positions": {rec.ids[(sim.dealer + o) % n]: names[o] for o in range(n)},
                "actions": list(rec.actions),
                "showdown": (sim.terminal == "showdown") if sim.finished else None,
                "contenders": [rec.ids[s] for s in sim.contenders] if sim.finished else None,
                "pot": sim.pot,
                "invested": {rec.ids[s]: sim.inv[s] for s in range(n)},
            })
        if ramb and not rec.stub:
            out["combined"] = self._combined(rec)
        return out

    def _combined(self, rec):
        """Net chips summed over the run of unresolved hands containing `rec`."""
        recs = self._recs
        lo = hi = rec.h
        while lo - 1 in recs and self._unres(recs[lo - 1]):
            lo -= 1
        while hi + 1 in recs and self._unres(recs[hi + 1]):
            hi += 1
        a, b = recs.get(lo), recs.get(hi + 1)
        if a is None or b is None or b.ids is None or a.ids is None:
            return None
        tot = {}
        for p in a.ids:
            sa = a.S.get(p)
            sb = b.S.get(p) if p in b.ids else 0
            if sa is None or sb is None:
                return {"first": lo, "last": hi, "net": None}
            tot[p] = sb - sa
        return {"first": lo, "last": hi, "net": tot}

    def _unres(self, rec):
        if rec.stub or rec.sim is None or not rec.finished:
            return True
        return bool(rec.flags) or bool(rec.sim.uncertain) or \
            any(rec.net.get(p) is None for p in rec.ids)


def _self_fail_add(self, name, tracker):
    if name not in self.self_fail:
        self.self_fail.append(name)
    tracker.stats["selfcheck_" + name.split(":")[0]] = \
        tracker.stats.get("selfcheck_" + name.split(":")[0], 0) + 1


def _has_flag(self, f):
    return f in self.flags


_Rec.self_fail_add = _self_fail_add
_Rec.has_flag = _has_flag
