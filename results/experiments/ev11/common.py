"""Shared helpers for the ev11 analysis scripts (run from season2-handoff/)."""
import csv, gzip, json, random, statistics
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
EXP = S2 / "results" / "experiments"
OUT = EXP / "ev11"
POS = ("button", "cutoff", "earlier", "small_blind", "big_blind")
BLIND = {"small_blind": 50, "big_blind": 100}
GUARD_BB = 6


def boot(vals, n=10000, seed=12345):
    vals = list(vals)
    r = random.Random(seed)
    k = len(vals)
    ms = sorted(statistics.fmean(vals[r.randrange(k)] for _ in range(k)) for _ in range(n))
    return statistics.fmean(vals), ms[int(.025 * n)], ms[int(.975 * n) - 1]


def load_matches(path):
    path = str(path)
    f = gzip.open(path, "rt") if path.endswith(".gz") else open(path)
    return [json.loads(l) for l in f]


def hero_hands(rec, hero):
    """hands the hero played: up to and including the hand it busted in, else all hands played."""
    s, n = 10000, 0
    for d in rec["per_hand_net"][hero]:
        n += 1
        s += d
        if s <= 0:
            break
    return n


def eligible(r):
    """Trigger geometry of ev_reraise (apart from the base decision): hero can re-raise, opener not all-in and started with >= 6 BB."""
    if r.get("pos") is None or r.get("opener_start") is None or r.get("opener_allin"):
        return False
    owed, st, ot, mn = r["owed"], r["hero_stack"], r["open_to"], r["min_raise_to"]
    return st > owed and st + (ot - owed) >= mn and r["opener_start"] >= GUARD_BB * 100


def rec_rows(path):
    """-> list of (table, arm, seed, rot, row, hands_of_match). Arm A = ev11_rec_debug (base plays), B = ev11_probe_debug (P1)."""
    out, hands = [], defaultdict(int)
    for rec in load_matches(path):
        if rec["status"] != "ok":
            raise SystemExit("failed match in %s" % path)
        t = rec["spec"]["tag"]
        h = hero_hands(rec, t["hero"])
        hands[t["arm"]] += h
        for row in rec.get("probe", []):
            out.append((t["table"], t["arm"], t["seed"], t["rot"], row))
    return out, dict(hands)
