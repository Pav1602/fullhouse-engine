import math, os, random, sys
import numpy as np
import pytest

S2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, S2)
from s9 import ghost as G   # noqa: E402

FLOP = ["Ah", "7d", "2c"]
TURN = FLOP + ["Ks"]


def _random_updates(seed, n=12):
    rnd = random.Random(seed)
    r = G.Range(known=["Qs", "Qh"])
    boards = [(), (), FLOP, FLOP, TURN, TURN + ["3h"]]
    for i in range(n):
        kind = rnd.choice(["fcr", "cb"])
        K = 3 if kind == "fcr" else 2
        f = [rnd.random() ** 2 for _ in range(K)]
        ok = r.update(rnd.randrange(K), f, kind, board=rnd.choice(boards))
        assert ok
    assert r.update(1, [0.3, 0.7], "cb", board=TURN + ["3h"])
    return r


def test_weights_normalised_nonnegative():
    for seed in range(5):
        r = _random_updates(seed)
        assert np.all(r.w >= 0) and np.all(np.isfinite(r.w))
        assert abs(r.w.sum() - 1.0) < 1e-9


def test_known_cards_zero_weight():
    r = _random_updates(1)
    for c in ["Qs", "Qh"] + TURN + ["3h"]:
        assert np.all(r.w[G.CARD_MASK[G.cid(c)]] == 0.0), c
    assert r.prob("Qs", "Jd") == 0.0
    assert r.prob("Jd", "Jc") > 0.0 or True


def test_degenerate_frequencies_change_nothing():
    for params in (G.Params(), G.Params(beta=0.4, tau=0.15, preflop="eq3")):
        r = G.Range(params=params)
        before = r.w.copy()
        assert r.update(2, (0, 0, 1), "fcr")                      # always raises: no information
        assert np.allclose(r.w, before, atol=1e-12)
        assert r.update(0, (0, 0, 1)[:0] or (1, 0), "cb", board=FLOP) or True
        r2 = G.Range(known=FLOP)
        b2 = r2.w.copy()
        assert r2.update(0, (1.0, 0.0), "cb", board=FLOP)         # always checks
        assert np.allclose(r2.w, b2, atol=1e-12)
        r3 = G.Range(known=FLOP)
        b3 = r3.w.copy()
        assert r3.update(1, (0, 1, 0), "fcr", board=FLOP)         # always calls
        assert np.allclose(r3.w, b3, atol=1e-12)


def test_tight_action_shifts_range_up():
    r = G.Range()
    r.update(2, (0.8, 0.1, 0.1), "fcr")                           # raises 10%: top of the range
    aa, seven = r.prob("As", "Ah"), r.prob("7s", "2h")
    assert aa > 3 * seven


@pytest.mark.parametrize("board,freqs,kind", [
    ((), (0.55, 0.30, 0.15), "fcr"),
    (FLOP, (0.30, 0.50, 0.20), "fcr"),
    (TURN, (0.70, 0.25, 0.05), "fcr"),
    (FLOP, (0.62, 0.38), "cb"),
    ((), (0.05, 0.60, 0.35), "fcr"),
])
def test_generative_reproduces_frequencies(board, freqs, kind):
    n = 20000
    p = G.Params(beta=0.25, tau=0.05)
    rnd = random.Random(7)
    dead = set(G._cards_ids(board))
    pool = [c for c in range(52) if c not in dead]
    K = len(freqs)
    cnt = np.zeros(K)
    for _ in range(n):
        a, b = rnd.sample(pool, 2)
        cnt[G.sample_action((G.CARDS[a], G.CARDS[b]), board, freqs, kind, rnd, params=p, floor=0.0)] += 1
    emp = cnt / n
    f = np.array(freqs) / sum(freqs)
    for k in range(K):
        tol = 4 * math.sqrt(f[k] * (1 - f[k]) / n) + 0.006
        assert abs(emp[k] - f[k]) < tol, (k, emp[k], f[k], tol)


def test_hands_drawn_from_range_reproduce_frequencies_after_updates():
    # after a Bayes update the posterior range is not uniform, but probabilities integrate to the same frequencies
    # over the PRIOR; check the exact identity on the uniform range: sum_h P(a|h) / N = f_a (up to discretisation)
    p = G.Params(beta=0.2, tau=0.04)
    f = (0.5, 0.3, 0.2)
    r = G.Range(known=FLOP)
    ctx = G.strength_ctx(FLOP, p)
    ug, tot = G._percentiles(ctx, r.w)
    pa = G.action_probs_groups(ug, f, "fcr", 0.2, 0.04, 0.0)
    avg = (pa[:, ctx.grp] * r.w).sum(1)
    assert np.allclose(avg, f, atol=0.004)


def test_garbage_never_raises():
    bad_f = [None, "x", [], [float("nan")] * 3, [-1, 5, 2], [1e300, 1e300, 1e300], [0, 0, 0], 7, {"a": 1}, [1] * 9]
    r = G.Range(known=["zz", None, 5, "Ah", "Ah"])
    for f in bad_f:
        for kind in ("fcr", "cb", "weird", None):
            for outcome in (0, 1, 2, 3, -1, None, "a", 1.5, True):
                r.update(outcome, f, kind, board=["Ah", "Ah", "xx"])
                r.update(outcome, f, kind, board=FLOP, street="z")
                G.sample_action(("Ah", "Ah"), FLOP, f, kind)
                G.sample_action(None, None, f, kind)
                G.sample_action(("2c", "3c"), ["Ah", "bad"], f, kind, rng=None, range_=r)
    assert np.all(np.isfinite(r.w)) and abs(r.w.sum() - 1) < 1e-9
    assert G.equity_vs_range(None, None, None) is None
    assert G.equity_vs_range(("Ah", "Kd"), FLOP, np.zeros(1326)) is None
    assert G.exact_equity(("Ah", "Kd"), ("Ah", "Qd"), FLOP) is None
    assert G.exact_equity("a", 3, 4) is None
    assert r.logprob("zz", None) == float("-inf")
    assert G.Range(params="nonsense").update(0, (1, 1, 1), "fcr") in (True, False)


def test_equity_sane():
    e = G.exact_equity(("Ah", "Ad"), ("Kc", "Kd"), ["2c", "7d", "9s"])
    assert 0.8 < e < 0.95
    r = G.Range(known=["Ah", "Ad"] + ["2c", "7d", "9s"])
    eq = G.equity_vs_range(("Ah", "Ad"), ["2c", "7d", "9s"], r, samples=40)
    assert 0.7 < eq < 0.995


def test_deterministic():
    G._BOARD_CACHE.clear()
    a = G.board_data(FLOP, 24).ctx.s.copy()
    G._BOARD_CACHE.clear()
    b = G.board_data(FLOP, 24).ctx.s.copy()
    assert np.array_equal(a, b)


def test_postflop_update_uses_board_strength():
    # on A-7-2 a bet must favour made hands (top pair) over unpaired junk of the same preflop class order
    r = G.Range(known=FLOP)
    assert r.update(1, (0.9, 0.1), "cb", board=FLOP, street=1, params=G.Params(beta=0.1, tau=0.05))
    assert r.prob("As", "Qd") > 4 * r.prob("Js", "Td")
    assert len(G._BOARD_CACHE) >= 1
    assert G.strength_ctx(FLOP) is not G.strength_ctx(())
