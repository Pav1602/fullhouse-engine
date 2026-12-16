"""Heads-up shove-or-fold solver on the class-vs-class equity matrix (exact card-removal weights, Monte Carlo equities).

Seat 0 = small blind (posts 0.5), seat 1 = big blind (posts 1); both stacks S (blind included).
  .venv/bin/python tools/solver/hu.py MATRIX_A.eq [MATRIX_B.eq]  -> solves S=2..12 on A, reports best-response gain on A (model) and B (independent matrix)
Library: load_eq, solve_hu, gains_hu.
"""
import sys
import numpy as np

NC = 169


def load_eq(path):
    a = np.fromfile(path, dtype=np.float64)
    return a[:NC * NC].reshape(NC, NC), a[NC * NC:].reshape(NC, NC)      # E (SB equity), W (joint weight, sums to 1)


def class_combos():
    n = np.zeros(NC)
    for a in range(52):
        for b in range(a + 1, 52):
            ra, rb, sa, sb = a >> 2, b >> 2, a & 3, b & 3
            hi, lo = max(ra, rb), min(ra, rb)
            c = hi * 13 + lo if (ra == rb or sa == sb) else lo * 13 + hi
            n[c] += 1
    return n


def action_values(E, W, S, x, y):
    """Counterfactual action values per class (per hand, big blinds): SB (fold, shove), BB (fold, call)."""
    shove = (W * (y[None, :] * (2 * S * E - S) + (1 - y[None, :]))).sum(1)
    fold = -0.5 * W.sum(1)
    call = ((W * x[:, None]) * (2 * S * (1 - E) - S)).sum(0)
    bfold = -((W * x[:, None])).sum(0)
    return fold, shove, bfold, call


def gains_hu(E, W, S, x, y):
    f, s, bf, c = action_values(E, W, S, x, y)
    g0 = np.maximum(f, s).sum() - ((1 - x) * f + x * s).sum()
    g1 = np.maximum(bf, c).sum() - ((1 - y) * bf + y * c).sum()
    return g0, g1


def solve_hu(E, W, S, iters=20000):
    x = np.full(NC, 0.5); y = np.full(NC, 0.5)
    R = np.zeros((4, NC)); xs = np.zeros(NC); ys = np.zeros(NC); ws = 0.0
    for t in range(1, iters + 1):
        f, s, bf, c = action_values(E, W, S, x, y)
        bs = (1 - x) * f + x * s; bb = (1 - y) * bf + y * c
        R[0] = np.maximum(0, R[0] + f - bs); R[1] = np.maximum(0, R[1] + s - bs)
        R[2] = np.maximum(0, R[2] + bf - bb); R[3] = np.maximum(0, R[3] + c - bb)
        xs += t * x; ys += t * y; ws += t
        tx = R[0] + R[1]; ty = R[2] + R[3]
        x = np.where(tx > 1e-15, R[1] / np.maximum(tx, 1e-300), 0.5)
        y = np.where(ty > 1e-15, R[3] / np.maximum(ty, 1e-300), 0.5)
    return xs / ws, ys / ws


if __name__ == "__main__":
    EA, WA = load_eq(sys.argv[1])
    EB, WB = load_eq(sys.argv[2]) if len(sys.argv) > 2 else (None, None)
    out = {}
    for S in range(2, 13):
        x, y = solve_hu(EA, WA, S)
        gA = gains_hu(EA, WA, S, x, y)
        gB = gains_hu(EB, WB, S, x, y) if EB is not None else (float("nan"),) * 2
        out[S] = (x, y)
        print("S=%2d  model gain SB %.6f BB %.6f | independent-matrix gain SB %.6f BB %.6f" % ((S,) + gA + gB), flush=True)
    np.savez_compressed(sys.argv[1].replace(".eq", "_hu_strat.npz"), **{"x%d" % S: v[0] for S, v in out.items()}, **{"y%d" % S: v[1] for S, v in out.items()})
