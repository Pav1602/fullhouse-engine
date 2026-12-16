"""Shared analysis helpers for the ev3 experiments (paired difference, bootstrap over seeds, firing bands). Hero id is "hero" in every arm."""
import gzip, json, random, statistics
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
R = S2 / "results/experiments/ev3/runs"
H = 400
BAND = [(0, 100), (100, 200), (200, 300), (300, 400)]


def load(name):
    p = R / (name + ".jsonl.gz")
    return [json.loads(l) for l in gzip.open(p, "rt")] if p.exists() else None


def boot(v, n=10000, seed=7):
    v = list(v); k = len(v)
    if k < 2:
        return [statistics.fmean(v) if v else float("nan"), float("nan"), float("nan")]
    r = random.Random(seed)
    m = sorted(statistics.fmean(v[r.randrange(k)] for _ in range(k)) for _ in range(n))
    return [statistics.fmean(v), m[int(.025 * n)], m[int(.975 * n) - 1]]


def check(recs):
    """every record ok, seats sum to zero, no bot errors; returns the number of bot errors."""
    for r in recs:
        assert r["status"] == "ok", r["spec"]["match_id"]
        assert sum(r["chip_delta"].values()) == 0, r["spec"]["match_id"]
    return sum(len(v) for r in recs for v in r["bot_errors"].values())


def key(r):
    t = r["spec"]["tag"]; return (t["table"], t["seed"], t["rot"])


def alive(r, who="hero"):
    c, out = 10000, []
    for x in r["per_hand_net"][who]:
        out.append(c > 0); c += x
    return out


def paired(A, B, tables=None, per_table=False):
    """hero chip difference A - B per (table, seed, rot); cluster = (table, seed) mean over rotations; bootstrap over clusters. tables: restrict / pool."""
    bb = {key(r): r["chip_delta"]["hero"] for r in B}
    d = defaultdict(list)
    for r in A:
        k = key(r)
        if tables is not None and k[0] not in tables:
            continue
        d[(k[0], k[1])].append(r["chip_delta"]["hero"] - bb[k])
    assert d and all(len(v) == 6 for v in d.values()), {k: len(v) for k, v in d.items() if len(v) != 6}
    return boot([sum(v) / (6 * H) for v in d.values()])


def level(recs, tables=None):
    cl = defaultdict(list)
    for r in recs:
        if tables is None or r["spec"]["tag"]["table"] in tables:
            cl[(r["spec"]["tag"]["table"], r["spec"]["tag"]["seed"])].append(r["chip_delta"]["hero"])
    return boot([sum(v) / (len(v) * H) for v in cl.values()])


def bust(recs, tables=None):
    return statistics.fmean(1.0 if r["final_stacks"]["hero"] == 0 else 0.0 for r in recs if tables is None or r["spec"]["tag"]["table"] in tables)


def rows(recs, kind, tables=None):
    """hero evidence rows: kind 'steal' (rung two) or 'rr' (rung one) or 'rr4'"""
    for r in recs:
        if tables is not None and r["spec"]["tag"]["table"] not in tables:
            continue
        for p in r.get("probe", []):
            if p.get("bot") != "hero":
                continue
            k = p.get("kind", "rr")
            if k == kind:
                yield r, p


def band_rate(recs, kind, lo, hi, tables=None, what="fired"):
    n = 0
    for r, p in rows(recs, kind, tables):
        if p.get(what) and lo <= p["hand_num"] < hi:
            n += 1
    hh = sum(sum(alive(r)[lo:hi]) for r in recs if tables is None or r["spec"]["tag"]["table"] in tables)
    return (100.0 * n / hh if hh else float("nan")), n, hh


def f1(x): return "%.1f" % x
def ci(t): return "%s [%s, %s]" % tuple(f1(x) for x in t)


def load_multi(names):
    out = []
    for n in names:
        r = load(n)
        if r is None:
            return None
        out += r
    return out


UNITS = {"mirror_ev2g": {"develop_mirror_ev2g"}, "crude_reraisers": {"develop_mirror_atlas_reraise"}, "mirror_fourbet": {"develop_mirror_atlas_fourbet"},
         "defender_call": {"develop_mirror_defender_call"}, "defender_raise": {"develop_mirror_defender_raise"},
         "ghost4": {"develop_ghost_field", "develop_ghost_loose", "develop_ghost_tight", "develop_ghost_aggressive"},
         "house5ref": {"develop_one_neutral", "develop_one_tight", "develop_one_loose", "develop_one_aggressive", "develop_mixed", "reference_bots"}}
UNITS["crude_reraisers"] = UNITS.pop("crude_reraisers")

SHIFTS = {"shift%d" % k: {"develop_shift%d_%s" % (k, n) for n in ("field", "loose", "tight", "aggressive")} for k in (1, 2, 3)}
