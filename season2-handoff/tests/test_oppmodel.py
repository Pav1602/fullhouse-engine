"""Opponent model tests. Run: .venv/bin/python -m pytest tests/test_oppmodel.py -q"""
import json, os, random, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from s9.oppmodel import OppModel                         # noqa: E402
from s9.obs import observe_hand, from_real_hand, from_engine_events, from_tracker_view   # noqa: E402

SPEC = {"keys": ["a", "b", "crash"], "nout": {"a": 3, "b": 2, "crash": 2}, "aux": [],
        "types": [{"name": "t0", "prior": 0.5, "alpha": {"a": [8, 1, 1], "b": [5, 5], "crash": [19, 1]}},
                  {"name": "t1", "prior": 0.5, "alpha": {"a": [1, 1, 8], "b": [5, 5], "crash": [19, 1]}}]}


def test_never_raises_on_garbage():
    m = OppModel(SPEC, kappa=1.0)
    rnd = random.Random(1)
    junk = [None, "x", 3, -1, 1e9, float("nan"), {}, [], ("a",), object()]
    for _ in range(2000):
        m.observe(rnd.choice(junk + ["a", "b", "zz"]), rnd.choice(junk + ["a", "b", "zz"]), rnd.choice(junk + [0, 1, 2, 9]))
        m.set_table(rnd.choice([junk, ["p", "q"], None]))
        m.predict(rnd.choice(junk + ["p"]), rnd.choice(junk + ["a", "b"]))
        m.update_hand(rnd.choice(junk + [{"players": ["p"]}, {}]))
        m.end_hand(rnd.choice([junk, None, ["p"]]))
    assert observe_hand(None) == [] and observe_hand({"players": 3}) == []


def test_predictions_sum_to_one_and_prior_without_data():
    m = OppModel(SPEC)
    m.set_table(["p", "q"])
    p = m.predict("p", "a")
    assert abs(p.sum() - 1) < 1e-9
    prior = 0.5 * np.array([.8, .1, .1]) + 0.5 * np.array([.1, .1, .8])
    assert np.allclose(p, prior)
    assert np.allclose(m.weights("p"), [.5, .5])
    for k in ("a", "b", "crash"):
        assert abs(m.predict("q", k).sum() - 1) < 1e-9


def test_converges_to_own_frequencies():
    m = OppModel(SPEC)
    m.set_table(["p"])
    rnd = random.Random(3)
    truth = [0.2, 0.5, 0.3]
    for _ in range(20000):
        m.observe("p", "a", rnd.choices([0, 1, 2], truth)[0])
    assert np.allclose(m.predict("p", "a"), truth, atol=0.02)


def test_pooling_moves_toward_table():
    solo = OppModel(SPEC, kappa=0.0)
    pool = OppModel(SPEC, kappa=2.0)
    for md in (solo, pool):
        md.set_table(["p", "q", "r"])
        for b in ("q", "r"):
            for _ in range(30):
                md.observe(b, "a", 2)
        md.end_hand(["p", "q", "r"])
    assert pool.predict("p", "a")[2] > solo.predict("p", "a")[2] + 0.1


def test_dead_seat():
    m = OppModel(SPEC)
    m.set_table(["p"])
    for _ in range(5):
        m.observe("p", "crash", 1)
    assert m.is_dead("p") and m.predict("p", "a")[0] > 0.9


def test_speed():
    import time
    spec = json.load(open(ROOT / "s9data" / "types_v0.json")) if (ROOT / "s9data" / "types_v0.json").exists() else None
    if spec is None:
        return
    m = OppModel(spec, kappa=1.0)
    ks = [k for k in spec["keys"] if k not in spec["aux"]]
    m.set_table(list("abcdef"))
    t = time.perf_counter()
    for i in range(300):
        m.observe("abcdef"[i % 6], ks[i % len(ks)], 0)
    m.end_hand(list("abcdef"))
    per_hand = time.perf_counter() - t
    t = time.perf_counter()
    for i in range(1000):
        m.predict("a", ks[i % len(ks)])
    per_pred = (time.perf_counter() - t) / 1000
    print("300 obs + end_hand: %.3f ms; predict %.1f us" % (per_hand * 1e3, per_pred * 1e6))
    assert per_hand < 0.02 and per_pred < 1e-3


def test_adapters_agree_real_vs_engine_vs_tracker():
    """Same hands through three adapters: real-file loader (action_log -> reconstruct), engine events, tracker."""
    sys.path.insert(0, str(ROOT / "sandbox"))
    import tempfile
    import match as official
    from tools.real_logs import reconstruct_match
    from s9.tracker import Tracker
    BOT = str(ROOT / "tests" / "helpers" / "chaos_bot.py")
    d = tempfile.mkdtemp(prefix="om_")
    os.environ.update({"TRK_CALM": "1", "TRK_DIR": d, "TRK_SEED": "4"})
    bots = {"b%d" % i: BOT for i in range(5)}
    res = official.run_match("om4", bots, n_hands=60, seed=2004)
    # (1) real-format file written from the engine's own hand records
    seats = {b: i for i, b in enumerate(res["bot_ids"])}
    hands = [{"hand_num": h["hand_num"], "street_ended": h["street"], "pot": h["pot"], "community_cards": h["community_cards"],
              "action_log": h["action_log"], "revealed_cards": h["revealed_cards"],
              "winners": [{"bot_id": w["bot_id"], "amount": w["amount"]} for w in h["winners"]], "my_decisions": []}
             for h in res["hands"]]
    f = os.path.join(d, "m.json")
    json.dump({"match_id": "om4", "tournament": "T", "round": 1, "status": "complete", "n_hands_target": 60, "seed": 1,
               "bots": [{"bot_id": b, "bot_name": b, "seat": seats[b], "final_stack": res["final_stacks"][b], "chip_delta": 0}
                        for b in res["bot_ids"]], "hands": hands}, open(f, "w"))
    real = {h.hand_num: from_real_hand(h) for h in reconstruct_match(f) if h.hand_num >= 0}
    eng = {h["hand_num"]: from_engine_events(h) for h in res["hands"]}
    # (2) tracker fed the requests one bot received
    reqs = [json.loads(l) for l in open(os.path.join(d, "b0.jsonl"))]
    tr = Tracker()
    tr.update({"type": "warmup"})
    for r in reqs:
        tr.update(r)
    n_cmp = 0
    for hn, e in eng.items():
        v = tr.get_hand(hn)
        t = from_tracker_view(v) if v else None
        o_e = observe_hand(e)
        if real.get(hn) is not None:
            assert observe_hand(real[hn]) == o_e, hn
            n_cmp += 1
        if t is not None:
            assert observe_hand(t) == o_e, hn
            n_cmp += 1
    assert n_cmp > 40


# ---------------------------------------------------------------- kin pooling
KSPEC = {"keys": ["a", "b"], "nout": {"a": 3, "b": 2}, "aux": [],
         "types": [{"name": "pop", "prior": 1.0, "alpha": {"a": [2.0, 1.0, 1.0], "b": [1.0, 1.0]}}]}


def _feed(models, hist):
    for md in models:
        md.set_table(["p", "q", "r"])
        for bot, key, o in hist:
            md.observe(bot, key, o)
        md.end_hand(["p", "q", "r"])


def test_kin_pi0_zero_is_shrinkage_exactly():
    base, off = OppModel(KSPEC), OppModel(KSPEC, kin_pi0=0.0)
    rnd = random.Random(5)
    hist = [(rnd.choice("pqr"), rnd.choice("ab"), rnd.randrange(2)) for _ in range(300)]
    _feed([base, off], hist)
    for b in "pqr":
        for k in "ab":
            assert np.array_equal(base.predict(b, k), off.predict(b, k))
    assert off.kin_weight("p", "q") == 0.0


def test_kin_weights_symmetric_bounded_and_sorted_by_evidence():
    m = OppModel(KSPEC, kin_pi0=0.1)
    hist = []
    for _ in range(40):
        hist += [("p", "a", 0), ("q", "a", 0), ("r", "a", 2)]      # p, q identical; r opposite
    _feed([m], hist)
    for x, y in (("p", "q"), ("p", "r"), ("q", "r")):
        w = m.kin_weight(x, y)
        assert 0.0 <= w <= 1.0 and w == m.kin_weight(y, x)
    assert m.kin_weight("p", "q") > 0.1 > m.kin_weight("p", "r")
    assert m.kin_weight("p", "q") > 0.8 and m.kin_weight("p", "r") < 0.01


def test_kin_pooling_moves_prediction_toward_kin_and_never_raises():
    on, off = OppModel(KSPEC, kin_pi0=0.2), OppModel(KSPEC)
    hist = [("q", "a", 0)] * 60 + [("p", "a", 0)] * 20 + [("r", "a", 2)] * 60
    _feed([on, off], hist)
    # an unseen key for p: its kin q shares nothing there, so pooling does not change a key neither has seen
    assert abs(on.predict("p", "b").sum() - 1) < 1e-9
    # p has little data on 'a'; its kin q has a lot, so the pooled estimate is closer to q's frequencies
    assert on.predict("p", "a")[0] >= off.predict("p", "a")[0] - 1e-12
    on.set_table(None); on.observe(object(), "a", 0); on.predict([], "a")
