"""Live opponent model: wiring, truth, no decision change, it fired, budget, garbage, validator.

  .venv/bin/python -m pytest tests/test_live_model.py -q -s        # about 8-10 min on a busy machine

Bundles are built into NEW folders only (bots/variants/live_model, bots/variants/live_model_debug) plus a
scratch base build under results/live_model/. bots/skantbot9 and the other variants are never touched.
At most 4 matches run in parallel.
"""
import copy
import gzip
import importlib.util
import json
import os
import random
import shutil
import sys
import tempfile
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pytest

S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2))
sys.path.insert(0, str(S2 / "sandbox"))

from bench.contract import contract as C                       # noqa: E402
from bench.compare import compare                              # noqa: E402
from bench.runner import MatchSpec, run_specs, RUNS_ROOT       # noqa: E402
from tools import bundle as B                                  # noqa: E402

SCRATCH = S2 / "results" / "live_model"
# Tests build into results/live_model/ (never in place under bots/variants/, where other workers' runs may read them);
# the same builds are copied to bots/variants/live_model{,_debug}/ by hand with an atomic rename.
LIVE_DIR = SCRATCH / "live_model"
DEBUG_DIR = SCRATCH / "live_model_debug"
BASE_DIR = SCRATCH / "base"
RECORDS = S2 / "results" / "s9_equiv" / "records.jsonl.gz"
TYPES = S2 / "s9data" / "types_v0.json"
REFS = [str(S2 / "bots" / n) for n in ("aggressor", "mathematician", "ref_bot_2", "shark", "template")]
HOUSE = S2 / "pool" / "house"
REPORT = {}                      # numbers printed at the end (and used for the notes)


def _house(*names):
    return [str(HOUSE / ("nlhe6-" + n)) for n in names]


def _write(d, **kw):
    text, _ = B.build(**kw)
    d.mkdir(parents=True, exist_ok=True)
    (d / "bot.py").write_text(text, encoding="utf-8")
    return d / "bot.py"


@pytest.fixture(scope="session", autouse=True)
def bundles():
    _write(LIVE_DIR, live_model=True)
    _write(DEBUG_DIR, live_model=True, debug=True)
    _write(BASE_DIR)
    yield
    for d in RUNS_ROOT.glob("lm_*"):
        shutil.rmtree(d, ignore_errors=True)
    print("\nLIVE-MODEL REPORT", json.dumps(REPORT, indent=1, sort_keys=True, default=str))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="session")
def records():
    if not RECORDS.exists():
        from tools import record_s8
        record_s8.main([])
    by = {}
    with gzip.open(RECORDS, "rt", encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            by.setdefault(d["m"], []).append(d["state"])
    return by


# ---------------------------------------------------------------------------------------------------
# wrapper bot: runs the debug bundle inside a real match, dumps the live model state and RSS
# ---------------------------------------------------------------------------------------------------
WRAPPER = '''\
import importlib.util, json
_spec = importlib.util.spec_from_file_location("live_bundle", %(bundle)r)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
_OUT, _RSS, _REQ = %(out)r, %(rss)r, %(req)r
_last = [None]
_n = [0]

def _rss_kb():
    for l in open("/proc/self/status"):
        if l.startswith("VmRSS"):
            return int(l.split()[1])

def decide(state):
    r = _mod.decide(state)
    if isinstance(state, dict) and state.get("type") == "action_request":
        _n[0] += 1
        if _REQ:
            with open(_REQ, "a") as f:
                f.write(json.dumps(state) + "\\n")
        L = _mod.LIVE
        k = (L.hands_tracked, len(L.skipped), L.errors)
        if k != _last[0]:
            _last[0] = k
            with open(_OUT, "w") as f:
                json.dump(L.snapshot(), f)
        if _n[0] %% 40 == 0:
            with open(_RSS, "a") as f:
                f.write("%%d %%s %%d\\n" %% (_n[0], state.get("hand_id"), _rss_kb()))
    return r
'''


def _truth_worker(args):
    """One official match (subprocess mode). Returns engine ground truth per hand and the bot's own live snapshot."""
    name, seed, n_hands, live_seat, opp_dirs, bundle = args[:6]
    engine = args[6] if len(args) > 6 else "2026"
    kw = args[7] if len(args) > 7 else {}                 # 2027 only: small_blind, big_blind, starting_stack
    os.environ["USE_DOCKER"] = "false"
    if engine == "2027":
        # engine_2027/ first on the path, and no 2026 engine/sandbox/match module left in this (forked) process
        for m in [m for m in sys.modules if m in ("sandbox", "engine", "match") or m.startswith(("sandbox.", "engine."))]:
            del sys.modules[m]
        sys.path.insert(0, str(S2 / "engine_2027"))
    from sandbox.match import run_match
    import sandbox.match as _sm
    assert (Path(_sm.__file__).resolve().parent.parent == S2 / "engine_2027") == (engine == "2027"), _sm.__file__
    from s9.obs import from_engine_events, observe_hand
    tmp = Path(tempfile.mkdtemp(prefix="lmtruth_"))
    try:
        w = tmp / "live"
        w.mkdir()
        out, rss = tmp / "snap.json", tmp / "rss.txt"
        dump = os.environ.get("LM_DUMP")          # debugging aid: keep the observer's requests and the engine record
        reqf = str(tmp / "req.jsonl") if dump else ""
        (w / "bot.py").write_text(WRAPPER % {"bundle": str(bundle), "out": str(out), "rss": str(rss), "req": reqf})
        order = list(opp_dirs)
        ids = [Path(d).name for d in opp_dirs]
        # Repeatable matches: the reference bots call random.* unseeded, so without this two runs of the same match differ (the observer then busts at
        # different hands and the number of observations compared moved between 9.5k and 17k). Every opponent is wrapped in the seeded shim of
        # bench/seedshim.py (as bench/runner.py does for every bench match); the observer's own bundle is already deterministic.
        from bench.seedshim import make_shim
        order = [str(make_shim(d, i, seed, tmp / "shims")) for d, i in zip(order, ids)]
        order.insert(live_seat, str(w))
        ids.insert(live_seat, "live")
        res = run_match(name, dict(zip(ids, order)), n_hands=n_hands, seed=seed, **kw)
        hands = []
        for hd in res["hands"]:
            rec = from_engine_events(hd, name, kw.get("big_blind", 100))
            hands.append({"hand_num": hd["hand_num"], "players": rec["players"], "obs": observe_hand(rec),
                          "final_stacks": hd["final_stacks"]})
        snap = json.loads(out.read_text()) if out.exists() else None
        rss_rows = [l.split() for l in rss.read_text().splitlines()] if rss.exists() else []
        if dump:
            Path(dump).mkdir(parents=True, exist_ok=True)
            shutil.copy(tmp / "req.jsonl", Path(dump) / (name + ".req.jsonl"))
            (Path(dump) / (name + ".hands.json")).write_text(json.dumps(res["hands"]))
        return {"name": name, "ids": ids, "kw": kw, "hands": hands, "snapshot": snap, "rss": rss_rows,
                "bot_errors": res["bot_errors"], "n_hands": res["n_hands"], "final_stacks": res["final_stacks"]}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


TRUTH_MATCHES = [   # name, seed, live seat, opponents (seat order, five)
    ("lt0", 7101, 0, REFS),
    ("lt1", 7102, 3, _house("neutral-e0", "tight-e0", "loose-e0", "aggressive-e0") + [REFS[3]]),
    ("lt2", 7103, 5, _house("neutral-e1-s0", "tight-e1-s0", "loose-e1-s0", "aggressive-e1-s0") + [REFS[1]]),
    ("lt3", 7104, 2, _house("neutral-e0", "tight-e1-s1", "loose-e0", "aggressive-e1-s2") + [REFS[4]]),
    ("lt4", 7105, 4, [REFS[0], REFS[2]] + _house("tight-e0", "loose-e1-s1", "aggressive-e0")),
    ("lt5", 7106, 1, [REFS[3]] + _house("neutral-e1-s2", "tight-e1-s2", "loose-e1-s2", "aggressive-e1-s1")),
    # two more tables of softer opponents, so the observer usually survives all 400 hands (more observations compared)
    ("lt6", 7107, 3, _house("neutral-e0", "tight-e0", "tight-e1-s0", "neutral-e1-s0", "loose-e0")),
    ("lt7", 7108, 0, _house("tight-e1-s1", "neutral-e1-s1", "tight-e1-s2", "loose-e1-s0") + [REFS[4]]),
]


@pytest.fixture(scope="session")
def truth_results():
    jobs = [(n, s, 400, seat, opps, str(DEBUG_DIR / "bot.py")) for n, s, seat, opps in TRUTH_MATCHES]
    with ProcessPoolExecutor(max_workers=3) as ex:
        return list(ex.map(_truth_worker, jobs))


# 2027 engine (engine_2027/): up to 10 players, any blinds and stacks, applied actions in match_action_log, short all-ins reopen
_H = _house("neutral-e0", "tight-e0", "loose-e0", "aggressive-e0", "neutral-e1-s0", "tight-e1-s0", "loose-e1-s0", "aggressive-e1-s0")
TRUTH_MATCHES_2027 = [   # name, seed, live seat, opponents, engine kwargs
    ("g0", 8101, 0, REFS, {}),                                                             # default 50/100, 10000, 6 players
    ("g1", 8102, 4, REFS + _H[:4], {}),                                                    # 10 players
    ("g2", 8103, 2, REFS[:3] + _H[4:] + [REFS[4]], {}),                                    # 9 players
    ("g3", 8104, 1, _H[:5], {"small_blind": 5, "big_blind": 10, "starting_stack": 180}),   # tiny blinds, 18 BB stacks
    ("g4", 8105, 5, _H[3:8], {"small_blind": 100, "big_blind": 200, "starting_stack": 20000}),
    ("g5", 8106, 3, [REFS[2]] + _H[:2], {"small_blind": 25, "big_blind": 50, "starting_stack": 5000}),   # 4 players
    ("g6", 8107, 1, [_H[6]], {"small_blind": 10, "big_blind": 20, "starting_stack": 2000}),            # heads-up
    ("g7", 8108, 0, _H[1:3] + _H[5:8], {}),
]


@pytest.fixture(scope="session")
def truth_results_2027():
    jobs = [(n, s, 400, seat, opps, str(DEBUG_DIR / "bot.py"), "2027", kw) for n, s, seat, opps, kw in TRUTH_MATCHES_2027]
    with ProcessPoolExecutor(max_workers=3) as ex:
        return list(ex.map(_truth_worker, jobs))


def test_a2_live_counts_equal_engine_truth_2027(truth_results_2027):
    sizes = sorted({len(r["ids"]) for r in truth_results_2027})
    assert 10 in sizes or 9 in sizes
    assert any(r["kw"].get("big_blind", 100) != 100 for r in truth_results_2027)
    _truth_compare(truth_results_2027, "a2027")


# ---------------------------------------------------------------------------------------------------
# (a) truth
# ---------------------------------------------------------------------------------------------------
def test_a_live_counts_equal_engine_truth(truth_results):
    _truth_compare(truth_results, "a")


def _truth_compare(truth_results, tag):
    model_keys = set(json.loads(TYPES.read_text())["keys"])     # observations on other keys are dropped by the model by design
    tot = Counter()
    rows = []
    for r in truth_results:
        snap = r["snapshot"]
        assert snap is not None, r["name"]
        assert snap["errors"] == 0 and snap["healthy"], (r["name"], snap["errors"])
        assert not r["bot_errors"]["live"], r["bot_errors"]["live"]
        consumed = set(snap["consumed"])
        skipped = {int(k): v for k, v in snap["skipped"].items()}
        assert consumed.isdisjoint(skipped)
        hands = r["hands"]
        all_hn = [h["hand_num"] for h in hands]
        # truth over exactly the hands the live model consumed
        truth = Counter()
        truth_unc = Counter()
        n_obs_unc = 0
        for h in hands:
            for bot, key, o in h["obs"]:
                if key not in model_keys:
                    tot["obs_unmodelled_key"] += 1
                    continue
                if h["hand_num"] in consumed:
                    truth[(bot, key, o)] += 1
                else:
                    truth_unc[(bot, key, o)] += 1
                    n_obs_unc += 1
        live = Counter()
        for bot, kd in snap["counts"].items():
            for key, outs in kd.items():
                for o, c in enumerate(outs):
                    if c:
                        live[(bot, key, o)] += c
        diff = {k: (truth.get(k, 0), live.get(k, 0)) for k in set(truth) | set(live) if truth.get(k, 0) != live.get(k, 0)}
        unc = [hn for hn in all_hn if hn not in consumed]
        flagged = [hn for hn in unc if hn in skipped]
        tail = [hn for hn in unc if hn not in skipped]
        # the unflagged unconsumed hands must be a pure suffix (after the observer's last request / bust / match end)
        busted = r["hands"][-1]["final_stacks"].get("live", 0) == 0      # absent from the last hand = dropped after a bust
        last_hn = all_hn[-1]
        pend = {int(k): v for k, v in snap["pending"].items()}
        assert set(pend) <= set(tail), (r["name"], pend)
        # not flagged and not consumed = hands the bot could not have finished: the last few (tail of the match, still
        # open when the match ended) or everything after the observer's own bust
        assert busted or all(hn >= last_hn - 8 for hn in tail), (r["name"], tail[:8], last_hn)
        assert not (set(skipped) - set(all_hn)), (r["name"], sorted(set(skipped) - set(all_hn))[:5])
        n_truth = sum(truth.values()) + n_obs_unc
        rows.append({"match": r["name"], "hands": len(all_hn), "consumed": len(consumed), "flagged_ambiguous": len(flagged),
                     "tail_unrequested": len(tail), "flag_reasons": dict(Counter(skipped[h] for h in flagged)),
                     "obs_compared": sum(truth.values()), "obs_equal": sum(min(truth[k], live.get(k, 0)) for k in truth),
                     "obs_differing_keys": len(diff), "obs_in_unconsumed_hands": n_obs_unc, "observer_busted": busted,
                     "live_hands_tracked": snap["hands_tracked"]})
        tot.update({"hands": len(all_hn), "consumed": len(consumed), "flagged": len(flagged), "tail": len(tail),
                    "obs_compared": sum(truth.values()), "obs_unc": n_obs_unc, "diff_keys": len(diff)})
        assert not diff, "match %s: %d (bot,key,outcome) cells differ, first: %s" % (r["name"], len(diff), list(diff.items())[:5])
    REPORT[tag + "_truth_per_match"] = rows
    REPORT[tag + "_truth_total"] = dict(tot)
    frac = tot["flagged"] / tot["hands"]
    REPORT[tag + "_flagged_fraction_of_hands"] = frac
    REPORT[tag + "_tail_hands"] = tot["tail"]
    assert tot["obs_compared"] > 10_000
    assert frac < 0.01, frac


# ---------------------------------------------------------------------------------------------------
# (b) no decision change
# ---------------------------------------------------------------------------------------------------
def _replay(args):
    mid, states, bundle = args
    m = load(bundle, "b_" + mid)
    assert m.decide({"type": "warmup"}) == {"ok": True}
    out = []
    for st in states:
        out.append(m.decide(copy.deepcopy(st)))
    info = None
    if hasattr(m, "LIVE"):
        s = m.LIVE.snapshot()
        info = {"hands_tracked": s["hands_tracked"], "obs": sum(s["obs_by_family"].values()), "errors": s["errors"]}
    return mid, out, info


def test_b_same_replies_as_base_on_10k_recorded_requests(records):
    mids, n = [], 0
    for m in sorted(records):
        if n >= 10_000:
            break
        mids.append(m)
        n += len(records[m])
    live_bundle, base_bundle = LIVE_DIR / "bot.py", BASE_DIR / "bot.py"
    jobs = [(m, records[m], b) for m in mids for b in (base_bundle, live_bundle)]
    with ProcessPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(_replay, jobs))
    n_cmp = n_diff = 0
    infos = []
    for i in range(0, len(res), 2):
        (m1, a, ia), (m2, b, ib) = res[i], res[i + 1]
        assert m1 == m2 and len(a) == len(b) == len(records[m1])
        for x, y in zip(a, b):
            n_cmp += 1
            n_diff += x != y
        infos.append(ib)
        assert ib["hands_tracked"] > 0 and ib["obs"] > 0 and ib["errors"] == 0, ib      # the live path really ran
    REPORT["b_requests_compared"] = n_cmp
    REPORT["b_replies_differing"] = n_diff
    REPORT["b_live_hands_tracked_in_replay"] = sum(i["hands_tracked"] for i in infos)
    assert n_cmp >= 10_000 and n_diff == 0


def test_b_paired_compare_is_exactly_zero():
    rep = compare(str(LIVE_DIR), str(BASE_DIR), [REFS], [1], 200, workers=3, run_id="lm_paired", timeout_s=1200)
    assert rep["n_failed"] == 0
    diffs = rep["paired_match_diffs_chips"]
    assert len(diffs) == 6
    REPORT["b_paired_diffs_chips"] = diffs
    assert all(v == 0 for v in diffs.values()), diffs
    assert rep["overall"]["diff_bb100"] == 0.0


# ---------------------------------------------------------------------------------------------------
# (c) it fired: real subprocess match and a container match
# ---------------------------------------------------------------------------------------------------
def _dbg_spec(mid, hands, seed):
    opps = _house("neutral-e0", "tight-e0", "loose-e1-s0", "aggressive-e0") + [REFS[1]]
    bots = [str(DEBUG_DIR)] + opps
    ids = ["live"] + [Path(o).name for o in opps]
    return MatchSpec(bots=bots, ids=ids, seed=seed, hands=hands, match_id=mid, tag={"arm": "dbg"}), ids[1:]


def _check_fired(rec, opp_ids, hands):
    assert rec["status"] == "ok", rec.get("error") or rec["status"]
    assert not rec["bot_errors"]["live"], rec["bot_errors"]["live"]
    d = rec["dbg"]["live"]
    c = d["counts"]
    assert c.get("live.hands_tracked", 0) > 0 and c.get("live.obs_total", 0) > 0, c
    for o in opp_ids:
        assert c.get("live.opp." + o[:24], 0) > 0, (o, c)
    assert c.get("live.error", 0) == 0 and c.get("live.tracker_error", 0) == 0, c
    return {"decisions": c.get("dbg.decisions"), "replies_with_dbg": d["dbg_replies"], **{k: v for k, v in c.items() if k.startswith("live.")}}


def test_c_fired_in_real_subprocess_match():
    os.environ["BENCH_COLLECT_DBG"] = "1"
    try:
        spec, opp_ids = _dbg_spec("lm_c_sub", 400, 9301)
        rec = run_specs([spec], run_id="lm_c_sub", workers=1, mode="subprocess", timeout_s=900, progress=False)[0]
    finally:
        os.environ.pop("BENCH_COLLECT_DBG", None)
    REPORT["c_subprocess_counters"] = _check_fired(rec, opp_ids, 400)


def test_c_fired_in_container_match():
    os.environ["BENCH_COLLECT_DBG"] = "1"
    try:
        spec, opp_ids = _dbg_spec("lm_c_dock", 100, 9302)
        rec = run_specs([spec], run_id="lm_c_dock", workers=1, mode="docker", timeout_s=1500, progress=False)[0]
    finally:
        os.environ.pop("BENCH_COLLECT_DBG", None)
    REPORT["c_docker_counters"] = _check_fired(rec, opp_ids, 100)


# ---------------------------------------------------------------------------------------------------
# (d) budget and memory
# ---------------------------------------------------------------------------------------------------
def test_d_added_time_per_decision(records):
    """Replays recorded real requests through the live bundle, timing exactly the live update (wall and CPU)."""
    m = load(LIVE_DIR / "bot.py", "d_time")
    m.decide({"type": "warmup"})
    wall, cpu = [], []
    for mid in sorted(records)[:3]:
        m.LiveModel.__init__(m.LIVE)                           # fresh live state per match

        def timed(state):
            t0, c0 = time.perf_counter(), time.thread_time()
            m.LiveModel.update(m.LIVE, state)
            cpu.append(time.thread_time() - c0)
            wall.append(time.perf_counter() - t0)
        m.LIVE.update = timed
        for st in records[mid]:
            m.decide(copy.deepcopy(st))
    n = len(wall)
    wall.sort()
    cpu.sort()
    REPORT["d_time"] = {"decisions": n, "wall_ms": {"mean": 1e3 * sum(wall) / n, "p99": 1e3 * wall[int(.99 * n)], "worst": 1e3 * wall[-1]},
                        "cpu_ms": {"mean": 1e3 * sum(cpu) / n, "p99": 1e3 * cpu[int(.99 * n)], "worst": 1e3 * cpu[-1]}}
    REPORT["d_time"]["loadavg_1min_during_test"] = os.getloadavg()[0]
    REPORT["d_time"]["cpus"] = os.cpu_count()
    # CPU time of the calling thread is the added cost; wall time on this machine is inflated by other jobs
    # (load average is recorded above), so wall is reported and bounded loosely, CPU is the 10 ms check.
    assert cpu[-1] < 0.010, REPORT["d_time"]
    assert wall[int(.5 * n)] < 0.010, REPORT["d_time"]


def test_d_memory_flat_over_1600_hands():
    # The bot busts in most long matches; seed 9501 on the lt7 table is the one (of four tried: 9500 bust at hand 843,
    # 9502 on another table at 903, 9503 at 1045) where it survived all 1,600 hands, so memory can be seen over the full length.
    seat, opps = TRUTH_MATCHES[7][2], TRUTH_MATCHES[7][3]
    r = _truth_worker(("lm1600", 9501, 1600, seat, opps, str(DEBUG_DIR / "bot.py")))
    rows = [(int(a), b, int(c)) for a, b, c in r["rss"]]
    hn = lambda hid: int(hid.rsplit("_h", 1)[1])
    by_hand = {}
    for n, hid, kb in rows:
        by_hand[hn(hid)] = kb
    hands = sorted(by_hand)
    played = r["n_hands"]
    early = [by_hand[h] for h in hands if 150 <= h < 300]
    late = [by_hand[h] for h in hands if h >= played - 150]
    REPORT["d_memory"] = {"hands_played": played, "rss_mb_at_hand_150-300_mean": sum(early) / len(early) / 1024 if early else None,
                          "rss_mb_last_150_mean": sum(late) / len(late) / 1024 if late else None,
                          "rss_mb_first": rows[0][2] / 1024, "rss_mb_max": max(k for _, _, k in rows) / 1024,
                          "samples": len(rows), "live_hands_tracked": r["snapshot"]["hands_tracked"]}
    assert played >= 1000, "match ended early (%d hands): cannot show flatness over 1,600 hands" % played
    assert early and late
    growth_mb = (sum(late) / len(late) - sum(early) / len(early)) / 1024
    REPORT["d_memory"]["growth_mb_early_to_late"] = growth_mb
    assert growth_mb < 3.0, REPORT["d_memory"]


# ---------------------------------------------------------------------------------------------------
# (e) garbage
# ---------------------------------------------------------------------------------------------------
JUNK = [None, "x", "", -1, -10 ** 12, 10 ** 15, 10 ** 400, 1.5, float("nan"), float("inf"), True, [], {}, [1, 2], {"a": 1},
        "raise", "teleport", "fold"]


def _mutate(st, rng):
    st = copy.deepcopy(st)
    mal = st.get("match_action_log")
    kind = rng.randrange(9)
    if kind == 0:
        st["match_action_log"] = rng.choice(JUNK)
    elif kind == 1 and mal:
        for _ in range(rng.randrange(1, 6)):
            e = rng.choice(mal)
            if isinstance(e, dict):
                e[rng.choice(["hand_num", "seat", "bot_id", "action", "amount"])] = rng.choice(JUNK)
    elif kind == 2 and mal:
        for _ in range(rng.randrange(1, 6)):
            e = rng.choice(mal)
            if isinstance(e, dict):
                e.pop(rng.choice(["hand_num", "seat", "bot_id", "action", "amount"]), None)
    elif kind == 3 and mal:
        mal[rng.randrange(len(mal))] = rng.choice(JUNK)
    elif kind == 4:
        st["players"] = rng.choice(JUNK + [[{"bot_id": 1}], [{}], [None]])
    elif kind == 5:
        st["action_log"] = rng.choice(JUNK + [[None, None], [{"action": "small_blind"}]])
    elif kind == 6:
        st["hand_id"] = rng.choice(JUNK + ["m_h-3", "m_hX", "m_h99999999"])
    elif kind == 7 and mal:
        rng.shuffle(mal)
    else:
        st.pop(rng.choice(list(st)), None)
    return st


def test_e_garbage_never_raises_and_degrades_sensibly(records):
    from s9 import live as L
    rng = random.Random(4242)
    spec = json.loads(TYPES.read_text())
    m = load(LIVE_DIR / "bot.py", "e_garbage")
    m.decide({"type": "warmup"})
    legal = {"fold", "check", "call", "raise", "all_in"}
    states = records[sorted(records)[0]][:1500]
    n_garbage = n_bad = 0
    worst_s = 0.0
    for i, st in enumerate(states):
        if i % 3 == 0:
            st = _mutate(st, rng)
            n_garbage += 1
        t0 = time.perf_counter()
        r = m.decide(st)                                   # never raises
        worst_s = max(worst_s, time.perf_counter() - t0)
        if isinstance(st, dict) and st.get("type") == "action_request":
            assert isinstance(r, dict) and r.get("action") in legal, (r, i)
        else:                                              # the mutation removed or broke "type": not a request, bot just acknowledges
            assert r == {"ok": True}, (r, i)
    # the live module itself (below the main guard) must also never raise on junk, and its read-only API must stay callable
    lm = L.LiveModel(spec)
    L_enabled = L.ENABLED
    L.ENABLED = True
    try:
        for st in [_mutate(s, rng) for s in states[:600]] + JUNK + [{"type": "action_request"}, {"type": "warmup"}]:
            t0 = time.perf_counter()
            lm.update(st)
            lm.update(None)
            worst_s = max(worst_s, time.perf_counter() - t0)
        stat = lm.status()
        assert lm.predict("nobody", "pf_first_b1") is None or len(lm.predict("nobody", "pf_first_b1")[0]) == 3
        assert lm.predict("x", "no_such_key") is None
        assert lm.flags("x") is None or isinstance(lm.flags("x"), dict)
        lm.current_hand()
        lm.predict_pooled("pf_first_b1")
        lm.snapshot()
    finally:
        L.ENABLED = L_enabled
    assert worst_s < 0.5, worst_s          # junk (e.g. a hand_id of 99999999) must not make an update slow
    REPORT["e_garbage"] = {"worst_update_s": worst_s, "decisions": len(states), "mutated_requests": n_garbage, "live_status_after": stat,
                           "live_errors_in_bundle_run": m.LIVE.status()}
    # sensible degradation: either the model stayed healthy, or it switched itself off and says so
    assert stat["healthy"] or stat["errors"] > 0
    # a clean stream after the junk: tracker recovers and the model counts again (fresh model, then junk, then real data)
    lm2 = L.LiveModel(spec)
    L.ENABLED = True
    try:
        for st in _mutate(states[0], rng), JUNK[3], states[0]:
            lm2.update(st)
        for st in records[sorted(records)[1]][:300]:
            lm2.update(st)
        assert lm2.healthy and lm2.hands_tracked > 5, lm2.status()
    finally:
        L.ENABLED = L_enabled


# ---------------------------------------------------------------------------------------------------
# (f) validator and contract
# ---------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("path", [LIVE_DIR / "bot.py", DEBUG_DIR / "bot.py"])
def test_f_bundle_passes_validator_and_contract(path):
    assert path.stat().st_size < 5 * 1024 * 1024
    r = C.check_bot(path)
    assert r["validator"]["passed"], r["validator"]
    assert r["static"]["ok"], r["static"]["findings"]
    assert r["dynamic"]["ok"], r["dynamic"]["findings"]
    assert r["dynamic_2027"]["ok"], r["dynamic_2027"]["findings"]
    assert (S2 / "bench" / "contract" / "schema_2027.json").exists()     # the updated check (2027 keys with fallback) is the one in use


def test_f_release_has_no_debug_key_and_default_build_is_unchanged():
    t, _ = B.build(live_model=True)
    assert "_dbg" not in t
    assert "TYPES_JSON" in t and "LIVE" in t
    d, _ = B.build()
    assert "s9/live.py" not in d and "TYPES_JSON" not in d


# ---------------------------------------------------------------------------------------------------
# obs adapters must not assume 50/100 blinds (found with the 2027 engine: blinds 5/10 .. 100/200)
# ---------------------------------------------------------------------------------------------------
def _open_raise_hand(bb, open_to):
    """3 players a (UTG), b (SB), c (BB); a opens to `open_to`, everybody else folds."""
    sb = bb // 2
    ev = [{"type": "blind", "bot_id": "b", "seat": 1, "action": "small_blind", "amount": sb, "pot": sb},
          {"type": "blind", "bot_id": "c", "seat": 2, "action": "big_blind", "amount": bb, "pot": sb + bb},
          {"type": "street_start", "street": "preflop"},
          {"type": "action", "bot_id": "a", "seat": 0, "action": "raise", "pot_after": sb + bb + open_to, "stack_after": 9000},
          {"type": "action", "bot_id": "b", "seat": 1, "action": "fold", "pot_after": sb + bb + open_to, "stack_after": 9000},
          {"type": "action", "bot_id": "c", "seat": 2, "action": "fold", "pot_after": sb + bb + open_to, "stack_after": 9000}]
    return {"hand_num": 0, "events": ev, "final_stacks": {"a": 9000, "b": 9000, "c": 9000}}


def _tracker_view(bb, open_to):
    sb = bb // 2
    base = {"match_id": "", "street": "preflop", "pot_before": sb + bb, "stack_before": 9000}
    return {"complete": True, "ambiguous_actions": False, "players": ["a", "b", "c"], "hand_num": 0, "sb": "b", "bb": "c",
            "blinds": [{"bot_id": "b", "amount": sb}, {"bot_id": "c", "amount": bb}],
            "actions": [dict(base, bot_id="a", action="raise", put_in=open_to, to_call=bb),
                        dict(base, bot_id="b", action="fold", put_in=0, to_call=bb - sb, pot_before=sb + bb + open_to),
                        dict(base, bot_id="c", action="fold", put_in=0, to_call=0, pot_before=sb + bb + open_to)]}


@pytest.mark.parametrize("bb", [20, 100, 200])
def test_obs_adapters_scale_open_size_with_the_big_blind(bb):
    from s9.obs import from_engine_events, from_tracker_view, observe_hand
    for rec in (from_engine_events(_open_raise_hand(bb, 3 * bb)), from_tracker_view(_tracker_view(bb, 3 * bb))):
        sz = [o for o in observe_hand(rec) if o[1] == "sz_open"]
        assert sz == [("a", "sz_open", 2)], (bb, sz)        # bin 2 = an open to 3 BB, whatever the blind level


@pytest.mark.parametrize("header,key,expect_flag", [("# flags: debug=True", "_dbg_timing", False),
                                                   ("# flags: debug=True", "_dbg", True),
                                                   ("# flags: debug=True", "other", True),
                                                   ("# flags: debug=False", "_dbg_timing", True)])
def test_f_contract_ignores_only_dbg_timing_and_only_in_debug_builds(tmp_path, header, key, expect_flag):
    src = header + "\nimport time\ndef decide(s):\n    if s.get('type') != 'action_request':\n        return {'ok': True}\n" \
          "    return {'action': 'fold', %r: {'t': time.perf_counter_ns()}}\n" % key
    p = tmp_path / "bot.py"
    p.write_text(src)
    for eng in ("2026", "2027"):
        res = C.check_bot_dynamic(p, engine=eng)
        kinds = {f["kind"] for f in res["findings"]}
        assert ("nondeterministic" in kinds) == expect_flag, (eng, header, key, kinds)


# ---------------------------------------------------------------------------------------------------
# a big blind posted all-in for less than nominal must not shrink the size bins (both engines, real engine code)
# ---------------------------------------------------------------------------------------------------
class _Scripted:
    """Fake bot process for sandbox.match._play_hand. Hand 0: p3 shoots, p0 calls, the rest fold (so p3 is left with a
    short stack and is the big blind of hand 1). Hand 1: the first player facing the blind opens to 3 big blinds."""

    def __init__(self, nominal_bb):
        self.bb, self.requests = nominal_bb, []

    def act(self, st):
        self.requests.append(st)
        hn = int(st["hand_id"][-4:])
        if st["can_check"]:
            return {"action": "check"}
        me = st["players"][st["seat_to_act"]]["bot_id"]
        if hn == 0:
            if me == "p3":
                return {"action": "all_in"}
            return {"action": "call"} if me == "p0" and st["amount_owed"] > 0 and st["current_bet"] > self.bb else {"action": "fold"}
        if st["current_bet"] <= self.bb:
            return {"action": "raise", "amount": 3 * self.bb}
        return {"action": "fold"}


def _short_bb_worker(engine):
    from collections import OrderedDict
    for m in [m for m in sys.modules if m in ("sandbox", "engine", "match") or m.startswith(("sandbox.", "engine."))]:
        del sys.modules[m]
    if engine == "2027":
        sys.path.insert(0, str(S2 / "engine_2027"))
        kw, bb = {"small_blind": 100, "big_blind": 200}, 200
        stacks0 = {"p0": 9880, "p1": 10000, "p2": 10000, "p3": 10000, "p4": 10000}      # p3 keeps 120 (< 200) if p0 wins
    else:
        kw, bb = {}, 100
        stacks0 = {"p0": 9940, "p1": 10000, "p2": 10000, "p3": 10000, "p4": 10000}      # p3 keeps 60 (< 100) if p0 wins
    from sandbox import match as M
    from engine.game import PokerEngine
    from s9.obs import from_engine_events, from_tracker_view, observe_hand
    from s9.tracker import Tracker
    ids = list(stacks0)
    for seed in range(200):                              # find a deal where p0 wins the shoot-out
        procs = {b: _Scripted(bb) for b in ids}
        log = []
        e0 = PokerEngine(hand_id="sb_h0000", bot_ids=ids, dealer_seat=0, starting_stacks=stacks0, seed=seed, **kw)
        r0 = M._play_hand(e0, procs, ids, log, 0, False)
        end = r0["final_stacks"]
        if 0 < end["p3"] < bb and end["p0"] > 10000:
            break
    else:
        raise AssertionError("no deal found")
    e1 = PokerEngine(hand_id="sb_h0001", bot_ids=ids, dealer_seat=1, starting_stacks=end, seed=seed + 1, **kw)
    r1 = M._play_hand(e1, procs, ids, log, 1, False)
    e2 = PokerEngine(hand_id="sb_h0002", bot_ids=ids, dealer_seat=2, starting_stacks=r1["final_stacks"], seed=seed + 2, **kw)
    M._play_hand(e2, procs, ids, log, 2, False)          # a later request completes hand 1 for the tracker
    posted = {e["bot_id"]: e["amount"] for e in r1["events"] if e["type"] == "blind"}
    tr = Tracker()                                       # one bot's view: p4 acts in both hands
    for r in procs["p4"].requests:
        tr.update(r)
    v = tr.get_hand(1)
    r1["hand_num"] = 1
    old = lambda rec: [o for o in observe_hand(rec) if o[1] == "sz_open"]
    return {"bb": bb, "posted_bb": posted["p3"], "view_ok": bool(v and v["complete"] and not v["ambiguous_actions"]),
            "view_big_blind": v.get("big_blind") if v else None,
            "engine_adapter": old(from_engine_events(r1, "x", bb)), "tracker_adapter": old(from_tracker_view(v)) if v else None}


@pytest.mark.parametrize("engine", ["2026", "2027"])
def test_obs_adapters_use_nominal_big_blind_when_bb_posts_short(engine):
    with ProcessPoolExecutor(max_workers=1) as ex:
        r = ex.submit(_short_bb_worker, engine).result()
    assert r["posted_bb"] < r["bb"], r                   # the big blind really was posted all-in for less than nominal
    assert r["view_ok"] and r["view_big_blind"] == r["bb"], r
    assert r["engine_adapter"] == [("p4", "sz_open", 2)], r      # 3 BB open: bin 2 only if the nominal blind is used
    assert r["tracker_adapter"] == [("p4", "sz_open", 2)], r
