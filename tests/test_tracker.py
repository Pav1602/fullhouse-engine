"""Tracker proof: replay each seat's real requests from official run_match
(subprocess mode) and compare with the engine's own record.

Run:  S2/.venv/bin/python -m pytest -s tests/test_tracker.py
"""
import copy
import json
import math
import os
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from s9.tracker import Tracker, position_names  # noqa: E402

_ENG = {}


def load_engine(year):
    """Import the official sandbox/match.py of the 2026 (repo root) or 2027
    (engine_2027/) engine into this process; both can be used side by side."""
    if year in _ENG:
        return _ENG[year]
    base = ROOT if year == 2026 else ROOT / "engine_2027"
    for k in [k for k in sys.modules if k == "match" or k == "engine" or k.startswith("engine.")]:
        del sys.modules[k]
    for b in (ROOT, ROOT / "engine_2027"):
        for q in (str(b), str(b / "sandbox")):
            while q in sys.path:
                sys.path.remove(q)
    sys.path.insert(0, str(base))
    sys.path.insert(0, str(base / "sandbox"))
    import match
    assert Path(match.__file__).resolve().parent.parent == base
    _ENG[year] = match
    sys.path.insert(0, str(ROOT))
    return match

BOT = str(ROOT / "tests" / "helpers" / "chaos_bot.py")
TIMES = []
STREETS = ("preflop", "flop", "turn", "river")

# (n_players, max_hands, count, calm)   calm = long passive matches, wild = early busts
PLAN = [(2, 400, 3, True), (2, 400, 3, False), (3, 400, 3, True), (3, 400, 3, False),
        (4, 400, 4, True), (4, 400, 3, False), (5, 400, 4, True), (5, 400, 3, False),
        (6, 400, 14, True), (6, 400, 8, False), (6, 150, 4, True),
        (7, 300, 2, True), (8, 300, 2, True), (9, 300, 2, True)]


def run_one(idx, n, hands, calm=False, year=2026, sb=None, bb=None, stack=None):
    official = load_engine(year)
    kw = {}
    if year == 2027:
        kw = dict(small_blind=sb or 50, big_blind=bb or 100, starting_stack=stack or 10000)
    d = tempfile.mkdtemp(prefix="trk_")
    os.environ["TRK_CALM"] = "1" if calm else "0"
    os.environ["TRK_DIR"] = d
    os.environ["TRK_SEED"] = str(idx)
    bots = {"b%d" % i: BOT for i in range(n)}
    res = official.run_match("m%d" % idx, bots, n_hands=hands, seed=1000 + idx, **kw)
    reqs = {}
    for b in bots:
        p = Path(d) / (b + ".jsonl")
        reqs[b] = [json.loads(l) for l in open(p)] if p.exists() else []
    import shutil
    shutil.rmtree(d, ignore_errors=True)   # the request dumps are read into memory above; do not leave them in /tmp
    return res, reqs


def engine_truth(hand):
    """Independent summary of one engine hand record."""
    ev = hand["events"]
    blinds = [e for e in ev if e["type"] == "blind"]
    acts = [e for e in ev if e["type"] == "action"]
    ids = list(hand["final_stacks"].keys())
    out = []
    prev_pot = sum(b["amount"] for b in blinds)
    for e in acts:
        out.append({"bot_id": e["bot_id"], "street": e["street"], "action": e["action"],
                    "put_in": e["pot_after"] - prev_pot, "pot_before": prev_pot,
                    "stack_after": e["stack_after"]})
        prev_pot = e["pot_after"]
    return {"ids": ids, "blinds": blinds, "acts": out}


def compare(res, reqs, observer, mism, ex, counts):
    tr = Tracker()
    tr.update({"type": "warmup"})
    for r in reqs[observer]:
        t0 = time.perf_counter()
        tr.update(r)
        TIMES.append(time.perf_counter() - t0)
    assert not tr.degraded, tr.errors
    hands = res["hands"]
    st0 = res.get("starting_stack", 10000)         # test oracle only
    nomsb, nombb = res.get("small_blind", 50), res.get("big_blind", 100)
    cur = {b: st0 for b in res["bot_ids"]}
    counts["cov_can_raise_false"] += sum(1 for r in reqs[observer] if r.get("can_raise") is False)
    obs_reqs = reqs[observer]
    counts["cap_windows"] += sum(1 for r in obs_reqs if len(r["match_action_log"]) >= 200)
    if hands and hands[-1]["final_stacks"].get(observer, 1) == 0:
        counts["observer_busted"] += 1

    def bad(cat, msg):
        mism[cat] += 1
        ex.setdefault(cat, msg)

    for i, hd in enumerate(hands):
        h = hd["hand_num"]
        tv = engine_truth(hd)
        ids = tv["ids"]
        s0 = {b: cur[b] for b in ids}
        view = tr.get_hand(h)
        counts["hands"] += 1
        if any(b["amount"] < (nomsb if k == 0 else nombb) for k, b in enumerate(tv["blinds"])):
            counts["cov_blind_short"] += 1
        if not tv["acts"]:
            counts["cov_zero_action_hand"] += 1
        if len(ids) < max(len(hands[0]["final_stacks"]), 2) and i and len(ids) != len(hands[i-1]["final_stacks"]):
            counts["cov_alive_list_shrank"] += 1
        if any(w["pot_type"] == "side" for w in hd["winners"]):
            counts["cov_side_pot"] += 1
        if len([w for w in hd["winners"] if w["pot_type"] == "main"]) > 1:
            counts["cov_split_main_pot"] += 1
        for b, s in hd["final_stacks"].items():
            cur[b] = s
        if view is None:
            counts["unobserved"] += 1          # after our last request (own bust / end)
            continue
        if view["self_check_failures"]:
            bad("selfcheck", "m=%s obs=%s h=%d %s" % (res["match_id"], observer, h, view["self_check_failures"]))
        if not view["complete"]:
            counts["incomplete"] += 1
            continue
        if not view["has_request"]:
            counts["cov_hand_without_request"] += 1
        if view["ambiguous_actions"]:
            counts["amb_actions"] += 1
            counts["amb_reason:" + ",".join(view["reasons"])] += 1
            pv = hands[i - 1] if i else None
            counts["amb_ctx: hand0=%s request=%s prev_showdown=%s" % (
                h == 0, view["has_request"], pv["showdown"] if pv else None)] += 1
            continue
        tag = "m=%s obs=%s h=%d" % (res["match_id"], observer, h)
        # players / order / stacks
        if view["players"] != ids:
            bad("players", "%s tracker=%s engine=%s" % (tag, view["players"], ids)); continue
        if view["start_stacks"] != s0:
            bad("start_stacks", "%s tracker=%s engine=%s" % (tag, view["start_stacks"], s0))
        # dealer, blinds
        nn = len(ids)
        d = h % nn
        if view["dealer"] != ids[d]:
            bad("dealer", "%s tracker=%s engine=%s" % (tag, view["dealer"], ids[d]))
        bl = [(b["bot_id"], b["amount"]) for b in tv["blinds"]]
        if [(b["bot_id"], b["amount"]) for b in view["blinds"]] != bl:
            bad("blinds", "%s tracker=%s engine=%s" % (tag, view["blinds"], bl))
        names = position_names(nn)
        if view["positions"][ids[d]] != names[0] or view["positions"][view["bb"]] != names[2 if nn > 2 else 1]:
            bad("positions", tag)
        # actions
        ta, ea = view["actions"], tv["acts"]
        if len(ta) != len(ea):
            bad("action_count", "%s tracker=%d engine=%d" % (tag, len(ta), len(ea))); continue
        raw_log = [e for e in res_log(res) if e["hand_num"] == h]
        for k, (x, y) in enumerate(zip(ta, ea)):
            for key in ("bot_id", "street", "action", "put_in", "pot_before"):
                if x[key] != y[key]:
                    bad("action_" + key, "%s #%d tracker=%s engine=%s" % (tag, k, {kk: x[kk] for kk in ("bot_id", "street", "action", "amount", "put_in", "pot_before", "raw_action", "raw_amount")}, y))
            if x["stack_before"] is not None and x["stack_before"] - x["put_in"] != y["stack_after"]:
                bad("action_stack", tag)
            counts["actions"] += 1
            if x["action"] == "all_in" and x["raw_action"] == "all_in" and x["raw_amount"] is None:
                counts["cov_allin_null_amount"] += 1
            if x["raw_action"] == "check" and x["action"] == "call":
                counts["cov_check_applied_as_call"] += 1
            if x["raw_action"] == "raise" and x["action"] == "raise" and isinstance(x["raw_amount"], int) \
                    and not isinstance(x["raw_amount"], bool) and x["raw_amount"] < x["amount"]:
                counts["cov_raise_below_min"] += 1
            if x["raw_action"] == "raise" and x["action"] == "all_in":
                counts["cov_raise_above_stack_to_allin"] += 1
            if x["raw_action"] not in ("fold", "check", "call", "raise", "all_in") and x["action"] == "fold":
                counts["cov_garbage_action_fold"] += 1
            counts["raw_mismatch"] += bool(x["raw_mismatch"])
            counts["free_check_fold"] += x["free_check_fold"]
        # in-hand lists: fold removes
        folded = set()
        for x in ta:
            exp_in = tuple(b for b in ids if b not in folded)
            if x["players_in"] != exp_in:
                bad("players_in", tag)
            if x["action"] == "fold":
                folded.add(x["bot_id"])
        # free fold flag, independent
        bets = defaultdict(int); curbet = 0; st = "preflop"
        bets = {b["bot_id"]: b["amount"] for b in tv["blinds"]}
        curbet = max(max(bets.values()), nombb if "small_blind" in res else 0)
        for x, e in zip(ta, [e for e in hd["events"] if e["type"] == "action"]):
            if e["street"] != st:
                st = e["street"]; bets = {}; curbet = 0
            owed = curbet - bets.get(e["bot_id"], 0)
            if x["to_call"] != owed:
                bad("to_call", "%s tracker=%s engine=%s" % (tag, x["to_call"], owed))
            if x["free_check_fold"] != (e["action"] == "fold" and owed == 0):
                bad("free_check_fold", tag)
            if e["action"] == "call":
                bets[e["bot_id"]] = bets.get(e["bot_id"], 0) + e["amount"]
            elif e["action"] in ("raise", "all_in"):
                bets[e["bot_id"]] = e["amount"]
            curbet = max(curbet, bets.get(e["bot_id"], 0))
        # raw fields vs match_action_log
        if len(raw_log) != len(ta):
            bad("raw_count", tag)
        else:
            for x, rl in zip(ta, raw_log):
                if (x["raw_action"], x["raw_amount"]) != (rl["action"], rl["amount"]) and \
                        not (isinstance(rl["amount"], float) and rl["amount"] != rl["amount"]):
                    bad("raw_fields", "%s %s vs %s" % (tag, x, rl))
        lastr = 100; cb = 0; sst = "preflop"
        for e in [e for e in hd["events"] if e["type"] == "action"]:
            if e["street"] != sst:
                sst = e["street"]; cb = 0; lastr = 100
            if e["action"] in ("raise", "all_in") and e["amount"] > cb:
                if e["amount"] - cb < lastr and cb > 0 or (cb == 0 and e["amount"] < 100):
                    counts["cov_short_allin_no_reopen"] += 1
                else:
                    lastr = max(lastr, e["amount"] - cb)
                cb = e["amount"]
        # showdown
        if view["showdown"] != hd["showdown"]:
            bad("showdown", "%s tracker=%s engine=%s" % (tag, view["showdown"], hd["showdown"]))
        # results
        if view["ambiguous_results"]:
            counts["amb_results"] += 1
            counts["res_reason:" + ",".join(view["reasons"])] += 1
            pv = hands[i - 1] if i else None
            counts["resamb_ctx: hand0=%s request=%s showdown=%s next_has_request=%s" % (
                h == 0, view["has_request"], hd["showdown"],
                bool(tr.get_hand(h + 1) and tr.get_hand(h + 1)["has_request"]))] += 1
            comb = view.get("combined")
            if comb and comb["net"] is not None:
                tot = {b: 0 for b in comb["net"]}
                for g in range(comb["first"], comb["last"] + 1):
                    for b, s in hands[g]["final_stacks"].items():
                        pass
                a = comb["first"]; z = comb["last"]
                for b in comb["net"]:
                    before = st0 if a == 0 else prior_stack(hands, a, b)
                    after = hands[z]["final_stacks"].get(b, 0)
                    if comb["net"][b] != after - before:
                        bad("combined", "%s span %d-%d %s tracker=%s engine=%s" % (tag, a, z, b, comb["net"][b], after - before))
                counts["combined_ok"] += 1
            continue
        for b in ids:
            en = hd["final_stacks"][b] - s0[b]
            if view["net"][b] != en:
                bad("net", "%s %s tracker=%s engine=%s" % (tag, b, view["net"][b], en))
        ew = sorted({w["bot_id"] for w in hd["winners"] if w["amount"] > 0})
        if sorted(view["winners"]) != ew:
            bad("winners", "%s tracker=%s engine=%s" % (tag, sorted(view["winners"]), ew))
        counts["results_checked"] += 1
    return tr


_LOGS = {}


def res_log(res):
    """Raw replies per hand rebuilt from engine records is impossible; use the
    last request of any bot holding the longest window instead."""
    return _LOGS[res["match_id"]]


def prior_stack(hands, idx, b):
    if idx == 0:
        return 10000
    return hands[idx - 1]["final_stacks"].get(b, 0)


def build_global_log(reqs):
    """Global raw log from the observer-independent union (for raw-field checks):
    take each request's window and merge by (hand_num, order)."""
    best = []
    for rs in reqs.values():
        for r in rs:
            w = r["match_action_log"]
            if w and (not best or len(w) >= 1):
                pass
    # collect all entries by hand: each hand's entries appear complete in the
    # window of the first request of a later hand held by any bot
    byhand = {}
    for rs in reqs.values():
        for r in rs:
            cnt = Counter()
            for e in r["match_action_log"]:
                cnt[e["hand_num"]] += 1
            tmp = defaultdict(list)
            for e in r["match_action_log"]:
                tmp[e["hand_num"]].append(e)
            for h, es in tmp.items():
                if len(es) > len(byhand.get(h, [])):
                    byhand[h] = es
    out = []
    for h in sorted(byhand):
        out += byhand[h]
    return out


PLAN_2027 = [  # (n, max_hands, count, calm, small_blind, big_blind, stack)
    (2, 400, 3, True, 50, 100, 10000), (3, 400, 3, True, 50, 100, 10000),
    (4, 400, 3, True, 50, 100, 10000), (6, 400, 8, True, 50, 100, 10000),
    (6, 400, 4, False, 50, 100, 10000), (5, 400, 3, True, 25, 50, 5000),
    (8, 400, 3, True, 100, 200, 3000), (10, 400, 6, True, 50, 100, 10000),
    (10, 300, 2, False, 10, 20, 400), (6, 400, 3, True, 10, 20, 400),
    (4, 300, 3, False, 50, 100, 250), (3, 300, 2, False, 50, 100, 180),
    (9, 400, 3, True, 5, 10, 20000), (2, 300, 3, False, 50, 100, 300),
    (7, 400, 3, True, 20, 40, 1500), (6, 400, 4, True, 100, 200, 600)]


def _job(args):
    """One match, every seat as observer. Runs in a worker process."""
    year, idx, n, hands, calm, sb, bb, stack = args
    mism = Counter(); ex = {}; counts = Counter()
    del TIMES[:]
    res, reqs = run_one(idx, n, hands, calm, year, sb, bb, stack)
    _LOGS[res["match_id"]] = build_global_log(reqs)
    counts["bust_matches"] += res["n_hands"] < hands
    for obs in res["bot_ids"]:
        if reqs[obs]:
            compare(res, reqs, obs, mism, ex, counts)
            counts["observers"] += 1
    return res["n_hands"], counts, mism, ex, list(TIMES)


def run_suite(year):
    from concurrent.futures import ProcessPoolExecutor
    jobs = []; idx = 0
    if year == 2026:
        for n, hands, c, calm in PLAN:
            for _ in range(c):
                idx += 1; jobs.append((2026, idx, n, hands, calm, None, None, None))
    else:
        for n, hands, c, calm, sb, bb, stack in PLAN_2027:
            for _ in range(c):
                idx += 1; jobs.append((2027, idx, n, hands, calm, sb, bb, stack))
    mism = Counter(); ex = {}; counts = Counter(); TIMES_ALL = []
    total_hands = 0
    with ProcessPoolExecutor(4) as pool:        # at most 4 matches at once
        for nh, c, m, e, ts in pool.map(_job, jobs):
            total_hands += nh; counts.update(c); mism.update(m); TIMES_ALL += ts
            for k, v in e.items():
                ex.setdefault(k, v)
    matches = len(jobs)
    print("\n==== TRACKER SUMMARY (%d engine) ====" % year)
    print("matches=%d engine_hands=%d observer_hand_views=%d" % (matches, total_hands, counts["hands"]))
    for k in sorted(counts):
        print("  %s = %d" % (k, counts[k]))
    print("MISMATCHES by category:")
    if not mism:
        print("  (none)")
    for k, v in sorted(mism.items()):
        print("  %s: %d   e.g. %s" % (k, v, ex[k]))
    seen = counts["hands"] - counts["unobserved"] - counts["incomplete"]
    print("complete observer hand-views: %d" % seen)
    print("ambiguous (actions) rate: %.3f%%" % (100.0 * counts["amb_actions"] / seen))
    print("ambiguous (results, incl. actions) rate: %.3f%%" % (100.0 * (counts["amb_results"] + counts["amb_actions"]) / seen))
    ts = sorted(TIMES_ALL)
    print("update time over %d updates: mean=%.3f ms  p99=%.3f ms  worst=%.3f ms" % (
        len(ts), 1000 * sum(ts) / len(ts), 1000 * ts[int(len(ts) * 0.99)], 1000 * ts[-1]))
    assert 1000 * sum(ts) / len(ts) < 1.0
    return matches, total_hands, counts, mism


def test_tracker_against_engine():
    matches, total_hands, counts, mism = run_suite(2026)
    for k in ("cov_allin_null_amount", "cov_check_applied_as_call", "cov_raise_below_min",
              "cov_raise_above_stack_to_allin", "cov_garbage_action_fold", "cov_side_pot",
              "cov_split_main_pot", "cov_short_allin_no_reopen", "cov_hand_without_request",
              "cov_alive_list_shrank", "cap_windows", "observer_busted", "free_check_fold"):
        assert counts[k] > 0, k
    assert matches >= 40 and total_hands >= 10000
    assert sum(mism.values()) == 0, dict(mism)


def test_tracker_against_engine_2027():
    matches, total_hands, counts, mism = run_suite(2027)
    # 2027 logs the applied action, so raw-reply coverage counters do not apply;
    # the 2027-specific situations must all occur instead.
    for k in ("cov_side_pot", "cov_split_main_pot", "cov_short_allin_no_reopen",
              "cov_hand_without_request", "cov_alive_list_shrank", "cap_windows",
              "observer_busted", "free_check_fold", "cov_can_raise_false",
              "cov_blind_short", "cov_zero_action_hand"):
        assert counts[k] > 0, k
    assert matches >= 40 and total_hands >= 10000
    assert sum(mism.values()) == 0, dict(mism)


def test_garbage_never_raises():
    tr = Tracker()
    junk = [None, 5, "x", [], {}, {"type": "action_request"},
            {"type": "action_request", "players": "no"},
            {"type": "action_request", "players": [1, 2]},
            {"type": "action_request", "hand_id": "m_h0003", "players": [
                {"bot_id": "a", "stack": 100}, {"bot_id": "b", "stack": "x"}],
             "action_log": [None, 5], "match_action_log": [None, {"hand_num": "x"}, 7,
                {"hand_num": 3, "seat": 0, "bot_id": "a", "action": [], "amount": float("nan")},
                {"hand_num": 3, "seat": 1, "bot_id": "b", "action": "raise", "amount": -1},
                {"hand_num": 3, "seat": 0, "bot_id": "a", "action": "raise", "amount": 10 ** 40},
                {"hand_num": 3, "seat": 0, "bot_id": "a", "action": "all_in", "amount": None},
                {"hand_num": 10 ** 9, "seat": 0, "bot_id": "a", "action": "call", "amount": "9"}]},
            {"type": "action_request", "hand_id": 7, "players": [{"bot_id": "a"}, {"bot_id": "b"}],
             "match_action_log": "zz"}]
    for j in junk * 3:
        tr.update(j)
    # still works afterwards with a sane request
    tr.update({"type": "action_request", "hand_id": "z_h0000", "seat_to_act": 0, "pot": 150,
               "current_bet": 100, "min_raise_to": 200, "amount_owed": 100,
               "players": [{"seat": 0, "bot_id": "a", "stack": 9950, "bet_this_street": 50, "is_folded": False, "is_all_in": False},
                           {"seat": 1, "bot_id": "b", "stack": 9900, "bet_this_street": 100, "is_folded": False, "is_all_in": False}],
               "action_log": [{"seat": 0, "action": "small_blind", "amount": 50},
                              {"seat": 1, "action": "big_blind", "amount": 100}],
               "match_action_log": []})


def test_blind_keys_and_internal_error():
    # 2027 stream with non-default blinds: with the small_blind/big_blind keys
    # and with them stripped (blinds then come from the action_log) the views agree.
    res, reqs = run_one(998, 4, 150, True, 2027, 25, 50, 5000)
    rs = reqs["b1"]
    a, b = Tracker(), Tracker()
    for r in rs:
        assert r["small_blind"] == 25 and r["big_blind"] == 50
        a.update(r)
        b.update({k: v for k, v in r.items() if k not in ("small_blind", "big_blind")})
    for h in a.hand_numbers():
        va, vb = a.get_hand(h), b.get_hand(h)
        assert va == vb
    # forced internal error: degraded flag set, tracker keeps working
    c = Tracker()
    orig = c._verify
    state = {"n": 0}

    def boom(*x):
        state["n"] += 1
        if state["n"] == 3:
            raise RuntimeError("injected")
        return orig(*x)
    c._verify = boom
    for r in rs:
        c.update(r)
    assert c.degraded and c.stats["errors"] == 1
    late = [h for h in a.hand_numbers() if h > 20]
    ok = sum(1 for h in late if c.get_hand(h) == a.get_hand(h))
    assert ok >= len(late) - 2, (ok, len(late))


def test_speed():
    res, reqs = run_one(999, 6, 400, calm=True)
    allreq = [r for rs in reqs.values() for r in rs]
    obs = max(reqs, key=lambda b: len(reqs[b]))
    rs = reqs[obs]
    tr = Tracker()
    ts = []
    for r in rs:
        t0 = time.perf_counter(); tr.update(r); ts.append(time.perf_counter() - t0)
    mean = sum(ts) / len(ts) * 1000; worst = max(ts) * 1000
    print("\nSPEED: %d updates mean=%.3f ms worst=%.3f ms" % (len(ts), mean, worst))
    assert mean < 1.0
