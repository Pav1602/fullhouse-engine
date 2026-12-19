"""Live opponent model: tracker + obs + oppmodel wired into the bot, behind the build flag `live_model`.

On every action_request (`live_update`): the tracker sees the request, then every hand the tracker has
finished and holds without action ambiguity is turned into observations (s9.obs.from_tracker_view /
observe_hand) and counted into the model, keyed by bot_id. A hand is counted exactly once and only when
complete: the current hand is NOT fed in while it is being played (feeding a partial hand would double
count at completion and break the "live counts == engine truth" property; its actions so far are in
`current_hand()` and in the request's own action_log). Hands the tracker cannot resolve (ambiguous, lost
entries, unobserved) are skipped and counted, never guessed.

Read-only interface for features (all through the singleton `LIVE`; every method returns None or a
neutral value instead of raising, and None whenever the model is off or has degraded):

  LIVE.predict(bot_id, key)           -> (probs, n_obs) | None    probs: tuple of floats summing to 1 over
                                         the key's outcomes (obs.OUTCOMES order, e.g. fold/call/raise);
                                         n_obs: int observations of that opponent behind this key
  LIVE.predict(bot_id, key, mode="shrink", m=.., c=..) -> ((q, 1-q), n): fold rate of that opponent shrunk to m with
                                         weight c, from its own counts on the key's base summed over regimes (ev_reraise)
  LIVE.predict_pooled(key)            -> (probs, n_obs) | None    same, from the summed counts of the opponents
                                         at the current table (not us), population prior ("unknown" type)
  LIVE.flags(bot_id)                  -> dict | None   {"dead": bool, "crashes": int, "crash_chances": int,
                                         "hands": int, "obs": int}
  LIVE.current_hand()                 -> dict | None   tracker's view of the hand being played (see method)
  LIVE.status()                       -> dict          {"on", "healthy", "tracker_degraded", "errors", ...}
  LIVE.keys()                         -> list of valid situation keys
Never raises. An internal error sets healthy False (predict etc. then return None) and counts `live.error`.
"""
import json as _json
import time as _time

from s9.counters import fired as _lfired
from s9.features import reanchor_on as _reanchor_on, newmatch_on as _newmatch_on
from s9.obs import from_tracker_view as _from_tracker_view, observe_hand as _observe_hand, is_aux as _is_aux
from s9.oppmodel import OppModel as _OppModel
from s9.tracker import Tracker as _LiveTracker

ENABLED = False         # tools/bundle.py --live-model flips this line; False = live_update() does nothing

_THRESHOLDS = (10, 30, 100)
_FAMILIES = (("pf_first", "pf_first"), ("pf_vs_raise", "pf_vs_raise"), ("pf_own", "pf_own"),
             ("pf_limped", "pf_limped"), ("pf_vs_multi", "pf_multi"), ("cbet_", "cbet"), ("probe_", "probe"),
             ("fbs_", "fbs"), ("fb_", "fb"), ("pb_", "pb"), ("rrbet_", "rrbet"), ("sz_", "sz"), ("crash", "crash"))
_STALE_HANDS = 8        # a finished hand the tracker still calls ambiguous this many hands later is given up on
_KEEP_LOG = 500
_KEEP_HANDS = 60        # tracker records older than this (and closed) are dropped: memory stays flat


def _family(key):
    for pre, fam in _FAMILIES:
        if key.startswith(pre):
            return fam
    return "other"


def _load_spec():
    from s9.typesdata import TYPES_JSON          # generated into the bundle by tools/bundle.py --live-model
    spec = _json.loads(TYPES_JSON)
    try:        # the postflop rules' keys (s9/pb_keys.py): bundled only with ev_stab / ev_cbet; absent = the spec as shipped
        from s9.pb_keys import pb_extend_spec as _pb_extend
        spec = _pb_extend(spec)
    except ImportError:
        pass
    try:        # the level and blind-seat keys (s9/lv_keys.py): bundled only with ev_lvkeys / ev_steal=v3; absent = the spec as it was
        from s9.lv_keys import lv_extend_spec as _lv_extend
        spec = _lv_extend(spec)
    except ImportError:
        pass
    try:        # the squeeze keys (s9/sq_keys.py): bundled only with ev_rr4_sq=v2; absent = the spec as it was
        from s9.sq_keys import sq_extend_spec as _sq_extend
        spec = _sq_extend(spec)
    except ImportError:
        pass
    return spec


class LiveModel:
    # class-level defaults so the read-only interface is safe before the first update
    model = None
    tr = None
    healthy = False
    errors = 0
    req = None
    table = ()
    me = None
    tot = {}
    skipped = {}
    hands_tracked = 0
    n_skipped = 0
    n_updates = 0

    def __init__(self, spec=None):
        self.model = None
        self.tr = None
        self.healthy = True
        self.errors = 0
        self.me = None
        self.table = []
        self.req = None
        self.done = set()
        self.tot = {}               # bot -> non-aux observations counted
        self.fam = {}               # family -> observations recorded
        self.hands_tracked = 0
        self.skipped = {}           # hand_num -> reason (most recent _KEEP_LOG)
        self.n_skipped = 0
        self.consumed = []          # hand numbers counted, in order
        self.t_track = []           # per-decision seconds, kept only as running aggregates
        self.t_model = []
        self.tmax_track = 0.0
        self.tmax_model = 0.0
        self.t_track_sum = 0.0
        self.t_model_sum = 0.0
        self.n_updates = 0
        try:
            self.model = _OppModel(spec if spec is not None else _load_spec())
            self.tr = _LiveTracker()
            self.tr.reanchor = _reanchor_on()
            self.tr.rebase = _newmatch_on()
        except Exception:
            self.healthy = False
            self.errors += 1
            self.model = None
            _lfired("live.error")

    # ------------------------------------------------------------------ ingestion
    def update(self, state):
        if self.model is None or self.tr is None:
            return
        t0 = _time.perf_counter()
        try:
            if not isinstance(state, dict) or state.get("type") != "action_request":
                return
            self.req = state
            was_degraded = self.tr.degraded
            err0 = self.tr.stats.get("errors", 0)
            self.tr._reanchored = False
            nrb = self.tr.rebased
            self.tr.update(state)
            if self.tr.rebased != nrb:        # newmatch: the tracker started over, so the hand numbers it gave out are void
                self.done = set()
                self.skipped = {}
                _lfired("live.rebase")
            if self.tr._reanchored:
                _lfired("live.reanchor")
            if self.tr.stats.get("errors", 0) > err0:
                _lfired("live.tracker_error", self.tr.stats["errors"] - err0)
            if self.tr.degraded and not was_degraded:
                _lfired("live.tracker_degraded")
            t1 = _time.perf_counter()
            if self.healthy:
                self._model_step(state)
            t2 = _time.perf_counter()
        except Exception:
            self._fail()
            t1 = t2 = _time.perf_counter()
        a, b = t1 - t0, t2 - t1
        self.n_updates += 1
        self.t_track_sum += a
        self.t_model_sum += b
        self.tmax_track = max(self.tmax_track, a)
        self.tmax_model = max(self.tmax_model, b)
        _lfired("live.t_track_us", int(a * 1e6))
        _lfired("live.t_track_us_max", int(a * 1e6))
        _lfired("live.t_model_us", int(b * 1e6))
        _lfired("live.t_model_us_max", int(b * 1e6))

    def _fail(self):
        self.healthy = False
        self.errors += 1
        _lfired("live.error")

    def _model_step(self, state):
        tr, model = self.tr, self.model
        try:
            pl = state.get("players")
            ids = [p["bot_id"] for p in pl]
            seat = state.get("seat_to_act")
            if isinstance(seat, int) and 0 <= seat < len(ids):
                self.me = ids[seat]
            if ids != self.table:
                self.table = ids
                model.set_table(ids)
        except Exception:
            pass
        last = tr._last
        if last is None or not tr._recs:
            return
        opened = set(tr._open)
        # iterate the records the tracker holds, never a numeric range (a junk hand_id such as ..._h99999999
        # would make a range loop run for hundreds of millions of steps)
        for h in sorted(tr._recs):
            if h not in self.done:
                self._examine(h, h not in opened or last - h > _STALE_HANDS)
        self._prune(last, opened)

    def _examine(self, h, final):
        tr = self.tr
        rec = tr._recs.get(h)
        if rec is None:
            if final:
                self._skip(h, "missing")
            return
        if not rec.finished or rec.stub or rec.sim is None:
            if final:
                self._skip(h, "unobserved" if rec.stub else "incomplete")
            return
        v = tr.get_hand(h)
        if v is not None and v["complete"] and not v["ambiguous_actions"] and v.get("players"):
            if v["self_check_failures"]:
                self._skip(h, "self_check")
                return
            self._consume(h, v)
        elif final:
            self._skip(h, (v["reasons"][0] if v and v.get("reasons") else "ambiguous"))

    def _skip(self, h, reason):
        self.done.add(h)
        self.n_skipped += 1
        self.skipped[h] = reason
        _lfired("live.hands_flagged")
        _lfired("live.hand_skip." + str(reason).split(":")[0][:24])

    def _consume(self, h, v):
        model = self.model
        rec = _from_tracker_view(v)
        if rec is None:
            self._skip(h, "no_record")
            return
        obs = _observe_hand(rec)
        before = {b: self.tot.get(b, 0) for b in {o[0] for o in obs}}
        for bot, key, o in obs:
            model.observe(bot, key, o)
            if not _is_aux(key):
                self.tot[bot] = self.tot.get(bot, 0) + 1
            f = _family(key)
            self.fam[f] = self.fam.get(f, 0) + 1
            _lfired("live.obs." + f)
        per = {}
        for bot, key, o in obs:
            per[bot] = per.get(bot, 0) + 1
        for bot, c in per.items():
            _lfired("live.opp." + str(bot)[:24], c)          # observations per opponent id (debug read-out)
        model.end_hand(rec["players"])
        model.set_table(self.table or rec["players"])
        self.done.add(h)
        self.consumed.append(h)
        self.hands_tracked += 1
        _lfired("live.hands_tracked")
        _lfired("live.obs_total", len(obs))
        for bot, b0 in before.items():
            if bot == self.me:
                continue
            for t in _THRESHOLDS:
                if b0 < t <= self.tot.get(bot, 0):
                    _lfired("live.opp_ge%d" % t)

    def _prune(self, last, opened):
        """Drop closed tracker records far behind the current hand (the tracker itself keeps every hand)."""
        recs = self.tr._recs
        cut = last - _KEEP_HANDS
        if len(recs) > 2 * _KEEP_HANDS and self.n_updates % 16 == 0:
            for h in [k for k in recs if k < cut and k not in opened]:
                if h in self.done:
                    del recs[h]
        if len(self.skipped) > _KEEP_LOG:                 # bookkeeping stays bounded even under junk input
            for h in sorted(self.skipped)[:len(self.skipped) - _KEEP_LOG]:
                del self.skipped[h]
        if len(self.done) > 4 * _KEEP_LOG:
            self.done = {h for h in self.done if h in recs or h > cut}
        if len(self.consumed) > 4 * _KEEP_LOG:
            del self.consumed[:len(self.consumed) - 4 * _KEEP_LOG]

    # ------------------------------------------------------------------ read-only interface
    def _ok(self):
        return ENABLED and self.healthy and self.model is not None

    def keys(self):
        return list(self.model.keys) if self.model is not None else []

    def predict(self, bot_id, key, mode=None, m=None, c=None):
        """mode None/"mixture": the type mixture (unchanged). mode "shrink": see _shrink (needs m and c)."""
        if mode == "shrink":
            return self._shrink(bot_id, key, m, c)
        if not self._ok():
            return None
        try:
            m = self.model
            i = m.kidx.get(key)
            if i is None:
                return None
            p = m.predict(bot_id, key)
            st = m.state.get(bot_id)
            n = int(round(st["N"][i])) if st else 0
            return tuple(float(x) for x in p), n
        except Exception:
            self._fail()
            return None

    def _shrink(self, bot_id, key, m0, c0):
        """Mode "shrink": rate of outcome 0 (fold) as (folds + m0*c0) / (n + c0), from THIS opponent's own counts only,
        summed over every key that shares the base of `key` (all table-size regimes). No type mixture, no population
        prior, no pooling across opponents. -> ((q, 1 - q), n) with n = observations behind it; None when off/unknown."""
        if not self._ok():
            return None
        try:
            mm = self.model
            if mm.kidx.get(key) is None or m0 is None or c0 is None:
                return None
            base = key.split("|", 1)[0]
            st = mm.state.get(bot_id)
            folds = tot = 0.0
            if st:
                for k, i in mm.kidx.items():
                    if k.split("|", 1)[0] == base:
                        K = int(mm.nout[i])
                        folds += float(st["n"][i, 0])
                        tot += float(sum(float(x) for x in st["n"][i, :K]))
            q = (folds + float(m0) * float(c0)) / (tot + float(c0))
            return (q, 1.0 - q), int(round(tot))
        except Exception:
            self._fail()
            return None

    def predict_pooled(self, key):
        if not self._ok():
            return None
        try:
            m = self.model
            i = m.kidx.get(key)
            if i is None:
                return None
            K = int(m.nout[i])
            cnt = [0.0] * K
            for b in self.table:
                if b == self.me:
                    continue
                st = m.state.get(b)
                if st:
                    for k in range(K):
                        cnt[k] += float(st["n"][i, k])
            pop = m.alpha[i, :K, m.names.index("unknown")]
            tot = sum(cnt) + float(pop.sum())
            p = [(cnt[k] + float(pop[k])) / tot for k in range(K)]
            return tuple(p), int(round(sum(cnt)))
        except Exception:
            self._fail()
            return None

    def flags(self, bot_id):
        if not self._ok():
            return None
        try:
            m = self.model
            st = m.state.get(bot_id)
            return {"dead": bool(m.is_dead(bot_id)),
                    "crashes": int(st["free_fold"]) if st else 0,
                    "crash_chances": int(st["free_chances"]) if st else 0,
                    "hands": int(st["hands"]) if st else 0,
                    "obs": int(self.tot.get(bot_id, 0))}
        except Exception:
            self._fail()
            return None

    def current_hand(self):
        """Tracker's view of the hand now being played, joined with the request. None when unavailable.
        {hand_num, street, me, players (ring order), positions {bot: name}, dealer, sb, bb,
         in_hand [not folded], all_in [bot ids], stacks {bot: stack now}, bets {bot: bet this street}, pot,
         to_act, actions [validated actions so far], tracker_flags [reasons the tracker doubts this hand]}"""
        if not self._ok() or self.req is None:
            return None
        try:
            st, tr = self.req, self.tr
            pl = st["players"]
            h = tr._last
            v = tr.get_hand(h) if h is not None else None
            out = {"hand_num": h, "street": st.get("street"), "me": self.me, "players": [p["bot_id"] for p in pl],
                   "in_hand": [p["bot_id"] for p in pl if not p.get("is_folded")],
                   "all_in": [p["bot_id"] for p in pl if p.get("is_all_in")],
                   "stacks": {p["bot_id"]: p.get("stack") for p in pl},
                   "bets": {p["bot_id"]: p.get("bet_this_street") for p in pl},
                   "pot": st.get("pot"), "to_act": pl[st["seat_to_act"]]["bot_id"],
                   "positions": None, "dealer": None, "sb": None, "bb": None, "actions": [], "tracker_flags": ["no_view"]}
            if v is not None and v.get("positions") is not None:
                out.update({"positions": v["positions"], "dealer": v.get("dealer"), "sb": v.get("sb"), "bb": v.get("bb"),
                            "actions": v.get("actions", []), "tracker_flags": list(v.get("reasons", []))})
            return out
        except Exception:
            self._fail()
            return None

    def status(self):
        tr = self.tr
        return {"on": ENABLED, "healthy": bool(self.healthy and self.model is not None), "errors": self.errors,
                "tracker_degraded": bool(tr.degraded) if tr is not None else True,
                "hands_tracked": self.hands_tracked, "hands_skipped": self.n_skipped,
                "updates": self.n_updates}

    # ------------------------------------------------------------------ test/debug read-out
    def snapshot(self):
        """Plain-data copy of the accumulated counts (used by tests; features should use predict)."""
        m = self.model
        counts = {}
        if m is not None:
            for b, st in m.state.items():
                counts[b] = {m.keys[i]: [int(round(x)) for x in st["n"][i, :int(m.nout[i])]]
                             for i in range(m.S) if st["N"][i] > 0}
        pending = {}
        if self.tr is not None:
            for h in sorted(self.tr._recs):
                if h not in self.done:
                    try:
                        v = self.tr.get_hand(h)
                        pending[h] = ",".join(v["reasons"]) if v and v.get("reasons") else "open"
                    except Exception:
                        pending[h] = "unreadable"
        return {"counts": counts, "consumed": list(self.consumed), "skipped": dict(self.skipped), "pending": pending,
                "hands_tracked": self.hands_tracked, "obs_by_family": dict(self.fam), "tot": dict(self.tot),
                "errors": self.errors, "healthy": self.healthy, "tracker_degraded": bool(self.tr.degraded) if self.tr else None,
                "tracker_errors": list(self.tr.errors) if self.tr else [],
                "t_track_mean_us": (self.t_track_sum / max(1, self.n_updates)) * 1e6,
                "t_model_mean_us": (self.t_model_sum / max(1, self.n_updates)) * 1e6,
                "t_track_max_us": self.tmax_track * 1e6, "t_model_max_us": self.tmax_model * 1e6,
                "n_updates": self.n_updates}


LIVE = LiveModel.__new__(LiveModel)       # initialised on first use (live_ensure), not at import
_LIVE_READY = False


def live_ensure():
    """Build the model once (spec parse, numpy arrays). main._warmup calls it so the cost is paid in warm-up."""
    global _LIVE_READY
    if ENABLED and not _LIVE_READY:
        _LIVE_READY = True
        LiveModel.__init__(LIVE)


def live_update(state):
    """Called by main._pipeline on every request. Never raises."""
    if not ENABLED:
        return
    try:
        live_ensure()
        LIVE.update(state)
    except Exception:
        try:
            _lfired("live.error")
        except Exception:
            pass
