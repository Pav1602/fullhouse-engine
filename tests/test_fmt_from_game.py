"""fmt_from_game (s9/fmt.py): blinds, big-blind-relative values and seat positions come from the game. Flag off by default.

  nice -n 19 .venv/bin/python -m pytest tests/test_fmt_from_game.py -q -p no:warnings      # a few minutes (replays use 3 processes, smoke matches 2)

  identity     ev3g's flags + fmt_from_game=on, rebuilt from today's sources, answers exactly like the frozen ev3g on the recorded 2026 corpus
               (10,405 requests, the corpus of tests/test_ev_rungs_v3.py); the same build without the flag too.
  scale        a recorded request stream with every chip amount multiplied by 2 (blinds 100/200, stacks 20,000): same action, raise size 2x, on a few hundred
               requests of the 2026 corpus (blinds inferred from the posted blinds) and of the 2027 corpus (blinds in the request).
  smoke        matches under engine_2027/ at 2, 3, 4, 8 and 10 seats and at blinds 25/50, 100/200 and 500/1000: no exception, no illegal reply, chips conserved.
Every bundle a test needs is built into a pytest temporary directory; nothing under bots/variants/ is written or rebuilt.
"""
import copy
import gzip
import importlib.util
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import pytest

S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2))

from tools import bundle as B                       # noqa: E402

RECORDS = S2 / "results" / "s9_equiv" / "records.jsonl.gz"
RECORDS_2027 = S2 / "results" / "experiments" / "format" / "corpus_2027.jsonl.gz"
FROZEN_EV3G = S2 / "results" / "experiments" / "ev3" / "frozen" / "ev3g" / "bot.py"
WORKER = S2 / "results" / "experiments" / "fmt2" / "fmt_match_worker.py"
EV3G_FLAGS = {"ev_reraise": "v12", "ev_steal": "on", "ev_rr4": "min:ind", "guard_can_raise": "on", "stack_from_game": "on"}
BUILD = None
REPORT = {}


@pytest.fixture(scope="session", autouse=True)
def builds(tmp_path_factory):
    global BUILD
    BUILD = tmp_path_factory.mktemp("fmt_bundles")
    yield
    print("\nFMT-FROM-GAME REPORT", json.dumps(REPORT, indent=1, sort_keys=True, default=str))


def _write(d, **kw):
    text, _ = B.build(**kw)
    d.mkdir(parents=True, exist_ok=True)
    f = d / "bot.py"
    f.write_text(text, encoding="utf-8")
    return f


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _streams(path, limit):
    by = {}
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            by.setdefault(d["m"], []).append(d["state"])
    mids, n = [], 0
    for m in sorted(by):
        if n >= limit:
            break
        mids.append(m)
        n += len(by[m])
    return {m: by[m] for m in mids}, n


def _scale(state, k):
    """Every chip amount of an action_request times k (integers); nothing else changes."""
    s = copy.deepcopy(state)
    for key in ("pot", "current_bet", "min_raise_to", "amount_owed", "your_stack", "your_bet_this_street", "small_blind", "big_blind"):
        if isinstance(s.get(key), int):
            s[key] *= k
    for p in s.get("players") or []:
        for key in ("stack", "bet_this_street"):
            if isinstance(p.get(key), int):
                p[key] *= k
    for e in (s.get("action_log") or []) + (s.get("match_action_log") or []):
        if isinstance(e.get("amount"), int):
            e["amount"] *= k
    return s


def _replay(args):
    mid, states, bundle, k = args
    m = _load(bundle, "r_%s_%d" % (mid, k))
    assert m.decide({"type": "warmup"}) == {"ok": True}
    return mid, [m.decide(_scale(s, k) if k != 1 else copy.deepcopy(s)) for s in states]


def _run(jobs):
    with ProcessPoolExecutor(max_workers=3) as ex:
        return list(ex.map(_replay, jobs))


# ------------------------------------------------------------------------------------------------ identity
def test_flag_on_at_the_standard_format_answers_exactly_like_the_frozen_ev3g():
    """0 of the 10,405 recorded 2026 requests (six seats, 50/100, 10,000) get a different reply from ev3g with fmt_from_game=on; the rebuilt flag-less build matches too."""
    if not RECORDS.exists() or not FROZEN_EV3G.exists():
        pytest.skip("records or frozen ev3g missing")
    fresh = _write(BUILD / "ev3g_fresh", live_model=True, flags=dict(EV3G_FLAGS))
    on = _write(BUILD / "ev3h_fresh", live_model=True, flags={**EV3G_FLAGS, "fmt_from_game": "on"})
    by, _ = _streams(RECORDS, 10_000)
    jobs = [(m, by[m], b, 1) for m in by for b in (FROZEN_EV3G, fresh, on)]
    res = _run(jobs)
    n = d_fresh = d_on = 0
    for i in range(0, len(res), 3):
        (_, fr), (_, fe), (_, o) = res[i:i + 3]
        assert len(fr) == len(fe) == len(o)
        for a, b, c in zip(fr, fe, o):
            n += 1
            d_fresh += a != b
            d_on += a != c
    REPORT["identity"] = {"requests": n, "differing_flagless_rebuild": d_fresh, "differing_flag_on": d_on}
    assert n >= 10_000 and d_fresh == 0 and d_on == 0


# ------------------------------------------------------------------------------------------------ scale invariance
def _compare_scaled(path, limit, k, bundle):
    by, n = _streams(path, limit)
    jobs = [(m, by[m], bundle, kk) for m in by for kk in (1, k)]
    res = _run(jobs)
    total = bad = exact = 0
    examples = []
    for i in range(0, len(res), 2):
        (mid, a), (_, b) = res[i:i + 2]
        for j, (x, y) in enumerate(zip(a, b)):
            total += 1
            exact += x.get("action") == y.get("action") and k * (x.get("amount") or 0) == (y.get("amount") or 0)
            same = x.get("action") == y.get("action") and (x.get("amount") in (None, 0) and y.get("amount") in (None, 0) or abs(k * (x.get("amount") or 0) - (y.get("amount") or 0)) <= k)
            if not same:
                bad += 1
                if len(examples) < 5:
                    examples.append({"m": mid, "i": j, "x": x, "y": y})
    REPORT.setdefault("scale_exact_size_matches", []).append([total, int(exact)])
    return total, bad, examples


def test_scale_invariance_2026_corpus_blinds_inferred_from_the_posted_blinds():
    """Blinds 100/200 and stacks 20,000 (every chip amount x2): same action and the same raise size in big blinds (to the chip: the bot truncates sizes to whole chips, so 201 chips at 100 is 403 at 200, not 402), for >= 300 recorded 2026 requests (no blind keys: the bot reads the posted blinds)."""
    if not RECORDS.exists():
        pytest.skip("records missing")
    on = _write(BUILD / "ev3h_scale", live_model=True, flags={**EV3G_FLAGS, "fmt_from_game": "on"})
    total, bad, ex = _compare_scaled(RECORDS, 1_200, 2, on)
    REPORT["scale_2026_x2"] = {"requests": total, "differing": bad, "examples": ex}
    assert total >= 300 and bad == 0, ex


def test_scale_invariance_2027_corpus_blinds_in_the_request():
    if not RECORDS_2027.exists():
        pytest.skip("2027 corpus missing")
    on = _write(BUILD / "ev3h_scale27", live_model=True, flags={**EV3G_FLAGS, "fmt_from_game": "on"})
    total, bad, ex = _compare_scaled(RECORDS_2027, 1_200, 2, on)
    REPORT["scale_2027_x2"] = {"requests": total, "differing": bad, "examples": ex}
    assert total >= 300 and bad == 0, ex


def test_scale_invariance_fails_without_the_flag_so_the_test_can_see_the_constants():
    """Control: ev3g (flag absent) on the same x2 stream answers differently somewhere (blind constants 50/100, value tables in 100-chip blinds)."""
    if not RECORDS.exists():
        pytest.skip("records missing")
    off = _write(BUILD / "ev3g_scale", live_model=True, flags=dict(EV3G_FLAGS))
    total, bad, ex = _compare_scaled(RECORDS, 1_200, 2, off)
    REPORT["scale_2026_x2_flag_off_control"] = {"requests": total, "differing": bad}
    assert bad > 0


# ------------------------------------------------------------------------------------------------ units
@pytest.fixture
def flag_on():
    import s9.features as F
    saved = dict(F.FLAGS)
    F.FLAGS["fmt_from_game"] = "on"
    import s9.fmt as M
    M._FM_SEEN.update({"sb": 0, "bb": 0})
    yield
    F.FLAGS.clear()
    F.FLAGS.update(saved)
    M._FM_SEEN.update({"sb": 0, "bb": 0})


def _req(sb, bb, n=6, log_extra=()):
    log = [{"seat": 1, "action": "small_blind", "amount": sb}, {"seat": 2, "action": "big_blind", "amount": bb}] + list(log_extra)
    return {"type": "action_request", "players": [{"seat": s} for s in range(n)], "action_log": log}


def test_blinds_from_keys_then_from_posted_blinds_then_default(flag_on):
    import s9.fmt as M
    r = _req(100, 200)
    r["small_blind"], r["big_blind"] = 100, 200
    assert M.resolve(r) == (100, 200)
    M._FM_SEEN.update({"sb": 0, "bb": 0})
    assert M.resolve(_req(250, 500)) == (250, 500)
    assert M.resolve(_req(250, 120)) == (250, 500)      # a short big blind posts 120: the largest blinds seen stay
    M._FM_SEEN.update({"sb": 0, "bb": 0})
    assert M.resolve({"action_log": []}) == (50, 100)
    assert M.blinds_bb({"action_log": []}) == 100
    s = _req(25, 50)
    out = M.features_state(s)
    assert out is not s and out["big_blind"] == 50 and out["small_blind"] == 25 and "big_blind" not in s
    assert M.features_state(r) is r
    assert M.chip_scale(_req(100, 200)) == 2.0 and M.chip_ref(_req(100, 200), 400) == 200.0
    M._FM_SEEN.update({"sb": 0, "bb": 0})
    assert M.chip_ref(_req(50, 100), 400) == 400 and M.chip_scale(_req(50, 100)) == 1.0


def test_flag_off_changes_nothing():
    import s9.features as F
    import s9.fmt as M
    assert not F.fmt_from_game_on()
    s = _req(100, 200)
    assert M.blinds_bb(s) is None and M.features_state(s) is s and M.chip_scale(s) == 1.0 and M.chip_ref(s, 400) == 400 and M.position_name(9, 4) is None


@pytest.mark.parametrize("n", [7, 8, 9, 10])
def test_positions_extra_early_seats_play_as_the_earliest_position(flag_on, n):
    import s9.fmt as M
    names = [M.position_name(n, o) for o in range(n)]
    assert names[:3] == ["BTN", "SB", "BB"] and names[-2:] == ["HJ", "CO"] and set(names[3:-2]) == {"LJ"} and len(names[3:-2]) == n - 5


def _positions_state(n, hero_off):
    """n seats, button seat 0 (SB seat 1, BB seat 2), the hero `hero_off` seats after the button."""
    log = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100}]
    return {"players": [{"seat": s, "bot_id": "b%d" % s} for s in range(n)], "seat_to_act": hero_off % n, "action_log": log}


def test_six_seat_names_and_the_old_default_are_unchanged_by_the_flag(flag_on):
    import s9.legacy_base as L
    for n in (2, 3, 4, 5, 6):
        for off in range(n):
            st = _positions_state(n, off)
            on = L.get_position_label(st)
            import s9.features as F
            F.FLAGS.pop("fmt_from_game")
            try:
                assert on == L.get_position_label(st), (n, off)
            finally:
                F.FLAGS["fmt_from_game"] = "on"
    st = _positions_state(8, 7)
    assert L.get_position_label(st) == "CO" and L.get_opp_position(st, 6) == "HJ" and L.get_opp_position(st, 3) == "LJ"
    assert L._bb({"action_log": [{"seat": 0, "action": "big_blind", "amount": 400}]}) == 400


def test_legacy_base_uses_the_old_constants_when_the_flag_is_off():
    import s9.legacy_base as L
    st = _positions_state(8, 7)
    assert L.get_position_label(st) == "LJ"               # the old map: seven seats after the button is not named
    assert L._bb({"action_log": [{"seat": 0, "action": "big_blind", "amount": 400}]}) == 100


# ------------------------------------------------------------------------------------------------ smoke matches
def _load_ok(limit=24.0):
    while float(open("/proc/loadavg").read().split()[0]) >= limit:
        time.sleep(2)


def _opponents(k):
    pool = ["bots/aggressor", "bots/mathematician", "bots/ref_bot_2", "bots/shark", "bots/template"]
    ghosts = sorted(p for p in (S2 / "pool" / "virtual" / "ghosts" / "bots").glob("g_*") if (p / "bot.py").exists())[:6]
    allb = [str(S2 / p) for p in pool] + [str(g) for g in ghosts]
    return allb[:k]


def _smoke(tmp, hero, seats, sb, bb, stack, hands=24, seed=7):
    opp = _opponents(seats - 1)
    ids = ["hero"] + ["o%d_%s" % (i, Path(o).name) for i, o in enumerate(opp)]
    bots = [str(hero)] + opp
    k = seed % seats
    bots = bots[1:1 + k] + [bots[0]] + bots[1 + k:]
    ids = ids[1:1 + k] + [ids[0]] + ids[1 + k:]
    d = tmp / ("m_%d_%d_%d_%d" % (seats, sb, bb, stack))
    d.mkdir(parents=True, exist_ok=True)
    spec = {"bots": bots, "ids": ids, "seed": seed, "hands": hands, "small_blind": sb, "big_blind": bb, "stack": stack, "match_id": "smoke%d_%d_%d" % (seats, bb, stack), "hero": "hero"}
    (d / "spec.json").write_text(json.dumps(spec))
    _load_ok()
    env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONPATH": str(S2)}
    p = subprocess.run(["nice", "-n", "19", sys.executable, str(WORKER), str(d / "spec.json"), str(d / "out.json")], cwd=str(S2), env=env, capture_output=True, text=True, timeout=1500)
    assert p.returncode == 0, p.stderr[-800:]
    return json.loads((d / "out.json").read_text())


SMOKE = [(2, 50, 100, 10000), (3, 50, 100, 10000), (4, 50, 100, 10000), (8, 50, 100, 10000), (10, 50, 100, 10000),
         (6, 25, 50, 10000), (6, 100, 200, 10000), (6, 500, 1000, 100000), (10, 100, 200, 20000)]


def test_smoke_matches_other_seat_counts_and_blinds_no_exception_only_legal_replies(tmp_path):
    hero = _write(BUILD / "ev3h_dbg", debug=True, live_model=True, flags={**EV3G_FLAGS, "fmt_from_game": "on"})
    with ThreadPoolExecutor(max_workers=2) as ex:
        outs = list(ex.map(lambda c: (c, _smoke(tmp_path, hero.parent, *c)), SMOKE))
    rows = []
    for (seats, sb, bb, stack), o in outs:
        h = o["dbg"].get("hero", {}).get("counts", {})
        bad_kinds = {k: v for k, v in o["fmt"]["corr"].items() if not k.endswith("benign")}
        row = {"seats": seats, "blinds": "%d/%d" % (sb, bb), "stack": stack, "hands": o["n_hands_played"], "hero_decisions": o["fmt"]["hero_decisions"],
               "first_request": o["fmt"]["first_request"], "corrected_illegal": bad_kinds, "hero_errors": o["bot_errors"]["hero"], "chips_conserved": o["chips_sum"] == o["chips_start_sum"],
               "guard_exception": h.get("guard.exception", 0), "feature_error": h.get("guard.feature_error", 0), "rung_errors": sum(v for k, v in h.items() if k.endswith(".error")),
               "tracker_degraded": h.get("live.tracker_degraded", 0), "fmt_blinds_not_100": h.get("fmt.blinds_not_100", 0), "max_decision_s": o["decision_time"]["hero"]["max_s"]}
        rows.append(row)
        assert o["status"] == "ok" and o["n_hands_played"] > 0
        assert not row["hero_errors"], row
        assert not bad_kinds, row
        assert row["chips_conserved"], row
        assert row["guard_exception"] == 0 and row["feature_error"] == 0 and row["rung_errors"] == 0, row
        assert o["fmt"]["first_request"]["n_players"] == seats and (o["fmt"]["first_request"]["big_blind"], o["fmt"]["first_request"]["small_blind"]) == (bb, sb), row
        assert row["hero_decisions"] > 0
    REPORT["smoke"] = rows
