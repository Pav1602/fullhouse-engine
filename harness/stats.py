"""Shared statistics for harness reports: bootstrap intervals, paired differences, mean and standard error.

One implementation of what season 2 scripts carried as ~70 copies.  Only numpy (already used by the harness) and the standard library.
Verified against the old copies by tests/test_stats.py (old helper imported by file path, same fixed arrays, equality to 1e-12).

Which arguments reproduce which existing helper (all paths relative to season2-handoff/, except the harness one):

  bench/compare.py:48 bootstrap_ci(vals, n_boot=10000, seed=12345, alpha=0.05)
      -> bootstrap_ci(vals, n_boot=10000, seed=12345)                  EXACT (same random.Random draws, same order, same index rule)
  bench/scorecard.py:50 boot(vals, n_boot=4000, seed=12345)
      -> bootstrap_ci(vals, n_boot=4000, seed=12345)                   EXACT (empty input gives nan,nan,nan in both)
  tools/gate1/gate_table.py:117 paired(base, cand, scn, seeds)  [per-seed difference cand - base on the seeds both arms have]
      -> paired(cand_map, base_map, key=None)  with {seed: value} maps; result["diffs"] = their d, sorted(result["diffs"]) = their common   EXACT
         (its interval, gate_table.py:109 boot_mean_ci, is reproduced by bootstrap_ci(x, n_boot=4000, engine="numpy", rng=<their Generator>);
          the Generator is shared and stateful in the old script, so pass the same object in the same call order; n == 1 gives the value
          itself as lo and hi there, where the python engine gives nan)
  tools/gate2/gate2_report.py:62 paired(rc, rr, seats=6)  [{scenario: {seed: mean over rotations of cand - ref}}, full clusters only]
      -> paired(rc, rr, key=None, value=<chip_delta / hands>, cluster=lambda k: (k[0], k[1]), cluster_size=<6, 8 or 10 by scenario>,
                on_incomplete="drop", n_boot=None)                      EXACT (result["cluster_values"][(scn, seed)])
         tools/gate2/gate2_report.py:35 boot / :48 boot_overall -> bootstrap_ci(v, n_boot=4000, seed=20261216) / stratified_bootstrap_ci(groups, 4000, 20261216)  EXACT
  results/experiments/ev3/lib3.py:44 paired(A, B, tables=None)  [cluster (table, seed) mean over 6 rotations / H, bootstrap seed 7, 10000]
      -> paired(A, B, key=key, value=<chip_delta hero>, cluster=lambda k: k[:2], scale=H, cluster_size=6, on_incomplete="raise",
                n_boot=10000, seed=7)                                   EXACT (their assert on cluster size is on_incomplete="raise")
         Difference: lib3 raises KeyError when A has a key that B lacks; here that pair is counted in unmatched_a.
  results/experiments/ev4/analyze4.py:51 paired(A, B, tables, ...)  [same as lib3 plus dropping bad pairs]
      -> same arguments as lib3, plus exclude=<is_bad(a) or is_bad(b)>, on_incomplete="drop"   EXACT when no pair is dropped, and when the
         dropped pairs are in clusters that are otherwise complete.  NOT EXACT when pairs are dropped AND another cluster is short of
         pairs: analyze4.py:70 compares len(v) + dropped (the dropped count over ALL clusters) with 6, so a short cluster survives
         because of pairs dropped elsewhere.  Here the dropped pairs are counted inside their own cluster only.  The old line is an error;
         the numerical difference is whatever that short cluster contributes (tests/test_stats.py shows one case).

How to call (one example each):

    from harness.stats import bootstrap_ci, cluster_bootstrap_ci, paired, mean_se
    bootstrap_ci([3, 1, 4, 1, 5], n_boot=2000, seed=1)                    # -> (mean, lo, hi)
    rows = [{"seed": 1, "chips": 40}, {"seed": 1, "chips": -10}, {"seed": 2, "chips": 25}]
    cluster_bootstrap_ci(rows, "seed", "chips", n_boot=2000, seed=1)      # whole seeds resampled
    r = paired(a_rows, b_rows, key=lambda r: (r["seed"], r["rot"]), value=lambda r: r["chips"],
               cluster=lambda k: k[0], n_boot=2000, seed=1)               # r["mean"], r["lo"], r["hi"], r["n_pairs"], r["unmatched_a"], r["unmatched_b"]
    mean_se([1.0, 2.0, 4.0])                                              # -> (mean, standard error); same numbers as harness/match_runner.py
"""
import math
import random
import statistics

import numpy as np

NAN = float("nan")


# ------------------------------------------------------------------ plain bootstrap
def _py_boot(vals, n_boot, rng, alpha):
    n = len(vals)
    means = sorted(statistics.fmean(vals[rng.randrange(n)] for _ in range(n)) for _ in range(n_boot))
    return means[int(alpha / 2 * n_boot)], means[int((1 - alpha / 2) * n_boot) - 1]


def bootstrap_ci(values, n_boot=10000, seed=12345, alpha=0.05, engine="python", rng=None):
    """Percentile bootstrap of the mean.  Returns (mean, lo, hi).

    engine="python": random.Random(seed) (or the Random passed as rng), index rule as bench/compare.py.  Fewer than 2 values: (mean, nan, nan);
    no values: (nan, nan, nan).
    engine="numpy": numpy Generator (rng, or default_rng(seed)); index matrix of shape (n_boot, n); np.percentile.  No values: nan triple.
    Percentile intervals on fewer than ~20 clusters are rough; the caller judges that.
    """
    if engine == "numpy":
        x = np.asarray(list(values), float)
        n = len(x)
        if n == 0:
            return NAN, NAN, NAN
        g = rng if rng is not None else np.random.default_rng(seed)
        m = x[g.integers(0, n, size=(n_boot, n))].mean(axis=1)
        return float(x.mean()), float(np.percentile(m, 100 * alpha / 2)), float(np.percentile(m, 100 - 100 * alpha / 2))
    if engine != "python":
        raise ValueError("engine must be 'python' or 'numpy'")
    vals = list(values)
    if not vals:
        return NAN, NAN, NAN
    mean = statistics.fmean(vals)
    if len(vals) < 2:
        return mean, NAN, NAN
    lo, hi = _py_boot(vals, n_boot, rng if rng is not None else random.Random(seed), alpha)
    return mean, lo, hi


def _getter(spec):
    if callable(spec):
        return spec
    if isinstance(spec, (tuple, list)):
        return lambda r: tuple(r[s] for s in spec)
    return lambda r: r[spec]


def cluster_bootstrap_ci(rows, cluster_key, value_key, n_boot=10000, seed=12345, alpha=0.05, weight="equal"):
    """Resample whole clusters (seeds, or (table, seed) pairs) with replacement.

    rows: iterable of dicts (or any objects); cluster_key / value_key: field name, tuple of names, or callable.
    weight="equal": statistic is the mean of the cluster means (each cluster counts once, as in the season 2 reports);
    weight="pooled": mean over all values of the drawn clusters (bigger clusters count more).
    Returns (mean, lo, hi) with the same conventions as bootstrap_ci; mean is the statistic on the original data.
    """
    ck, vk = _getter(cluster_key), _getter(value_key)
    groups = {}
    for r in rows:
        groups.setdefault(ck(r), []).append(vk(r))
    if weight == "equal":
        return bootstrap_ci([statistics.fmean(v) for v in groups.values()], n_boot, seed, alpha)
    if weight != "pooled":
        raise ValueError("weight must be 'equal' or 'pooled'")
    cl = [(sum(v), len(v)) for v in groups.values()]
    if not cl:
        return NAN, NAN, NAN
    mean = sum(s for s, _ in cl) / sum(c for _, c in cl)
    if len(cl) < 2:
        return mean, NAN, NAN
    rng, n = random.Random(seed), len(cl)
    stats = []
    for _ in range(n_boot):
        pick = [cl[rng.randrange(n)] for _ in range(n)]
        stats.append(sum(s for s, _ in pick) / sum(c for _, c in pick))
    stats.sort()
    return mean, stats[int(alpha / 2 * n_boot)], stats[int((1 - alpha / 2) * n_boot) - 1]


def stratified_bootstrap_ci(groups, n_boot=4000, seed=12345, alpha=0.05):
    """groups: {name: list of cluster values}.  Statistic = equal-weight mean of the group means; values resampled within each group.
    Empty groups are ignored.  Reproduces tools/gate2/gate2_report.py:48 boot_overall."""
    groups = {k: list(v) for k, v in groups.items() if v}
    if not groups:
        return NAN, NAN, NAN
    rng = random.Random(seed)
    point = statistics.fmean(statistics.fmean(v) for v in groups.values())
    ms = sorted(statistics.fmean(statistics.fmean(v[rng.randrange(len(v))] for _ in range(len(v))) for v in groups.values())
                for _ in range(n_boot))
    return point, ms[int(alpha / 2 * n_boot)], ms[int((1 - alpha / 2) * n_boot) - 1]


# ------------------------------------------------------------------ paired difference
def _index(rows, key, value):
    """-> {match key: (row, value)}; rows may be a mapping already keyed by match key."""
    out = {}
    items = rows.items() if hasattr(rows, "items") else ((key(r), r) for r in rows)
    for k, r in items:
        if k in out:
            raise ValueError("duplicate key %r in one arm" % (k,))
        out[k] = (r, value(r))
    return out


def paired(a_rows, b_rows, key=None, value=None, cluster=None, *, scale=None, exclude=None, cluster_size=None,
           on_incomplete="drop", n_boot=10000, seed=7, alpha=0.05, engine="python", rng=None):
    """Match the rows of two arms on `key`; difference = a - b.

    a_rows, b_rows: mapping {match key: row-or-number} or an iterable of rows (then `key` is needed: field name, tuple of names, or callable).
    value: callable / field name giving the number in a row; None means the row is the number.
    cluster: callable on the match key -> cluster id (for example lambda k: (table, seed)); None means every pair is its own cluster.
    scale: cluster value = sum(diffs) / (len(diffs) * scale), for example chips per hand; None means the plain mean of the diffs.
    exclude: callable(row_a, row_b) -> True drops that pair (bad match); drops are counted, and counted inside their own cluster.
    cluster_size: int or callable(cluster) -> int, the number of pairs a full cluster has (6 rotations).  A cluster with fewer than
        that many matched plus dropped pairs is incomplete: on_incomplete "drop" removes it, "raise" raises AssertionError, "keep" keeps it.
    Interval: bootstrap over the cluster values (n_boot=None or 0 skips it: lo = hi = nan).
    Returns dict: mean, lo, hi, n_pairs (pairs in kept clusters), n_clusters, unmatched_a, unmatched_b, dropped, incomplete (cluster ids
    removed), diffs {key: a - b} for all kept pairs, cluster_values {cluster: value}.
    """
    k_get = _getter(key) if key is not None else None
    v_get = _getter(value) if value is not None else (lambda r: r)
    for rows in (a_rows, b_rows):
        if not hasattr(rows, "items") and k_get is None:
            raise ValueError("key is needed when rows is not a mapping")
    ia, ib = _index(a_rows, k_get, v_get), _index(b_rows, k_get, v_get)
    unmatched_a = sum(1 for k in ia if k not in ib)
    unmatched_b = sum(1 for k in ib if k not in ia)
    by, dropped_in, dropped = {}, {}, 0
    for k, (ra, va) in ia.items():
        if k not in ib:
            continue
        rb, vb = ib[k]
        c = cluster(k) if cluster is not None else k
        if exclude is not None and exclude(ra, rb):
            dropped += 1
            dropped_in[c] = dropped_in.get(c, 0) + 1
            continue
        by.setdefault(c, {})[k] = va - vb
    incomplete = []
    if cluster_size is not None:
        for c in list(by):
            need = cluster_size(c) if callable(cluster_size) else cluster_size
            have = len(by[c]) + dropped_in.get(c, 0)
            if have < need:
                if on_incomplete == "raise":
                    raise AssertionError("cluster %r has %d pairs, expected %d" % (c, have, need))
                if on_incomplete == "drop":
                    incomplete.append(c)
                    del by[c]
                elif on_incomplete != "keep":
                    raise ValueError("on_incomplete must be 'drop', 'raise' or 'keep'")
    cv = {}
    for c, d in by.items():
        v = list(d.values())
        cv[c] = statistics.fmean(v) if scale is None else sum(v) / (len(v) * scale)
    diffs = {k: x for d in by.values() for k, x in d.items()}
    if n_boot:
        mean, lo, hi = bootstrap_ci(list(cv.values()), n_boot, seed, alpha, engine, rng)
    else:
        mean, lo, hi = (statistics.fmean(cv.values()) if cv else NAN), NAN, NAN
    return {"mean": mean, "lo": lo, "hi": hi, "n_pairs": len(diffs), "n_clusters": len(cv), "unmatched_a": unmatched_a,
            "unmatched_b": unmatched_b, "dropped": dropped, "incomplete": incomplete, "diffs": diffs, "cluster_values": cv}


# ------------------------------------------------------------------ mean and standard error (old harness)
def mean_se(values):
    """(mean, standard error) exactly as harness/match_runner.py:370-402 reports them: sample std (ddof=1) / sqrt(n);
    standard error 0.0 when n <= 1; mean 0.0 when empty."""
    arr = list(values)
    n = len(arr)
    mean = float(np.mean(arr)) if n > 0 else 0.0
    se = float(np.std(arr, ddof=1) / math.sqrt(n)) if n > 1 else 0.0
    return mean, se
