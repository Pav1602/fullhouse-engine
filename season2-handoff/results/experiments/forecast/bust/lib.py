"""Shared pieces of the bust autopsy (S2/results/experiments/bust). Nothing under bench/, sandbox/, engine/, s9/, bots/ is edited."""
import json, os, random, sys, time, zlib, itertools
from pathlib import Path
S2 = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(S2))
BUST = S2 / "results/experiments/bust"
HERO_DIR = "results/experiments/ev3/frozen/ev3g_debug"
GHOST4 = ["develop_ghost_field", "develop_ghost_loose", "develop_ghost_tight", "develop_ghost_aggressive"]
HOUSE5 = ["develop_one_neutral", "develop_one_tight", "develop_one_loose", "develop_one_aggressive", "develop_mixed"]
FAMILY = {n: "ghost" for n in GHOST4}; FAMILY.update({n: "house" for n in HOUSE5})
RK = "23456789TJQKA"
BB = 100


def scenarios():
    out = {}
    for f in ("ghost_v0", "house_v0"):
        for s in json.load(open(S2 / "pool/scenarios" / (f + ".json")))["scenarios"]:
            out[s["name"]] = s
    return out


def make_specs(seeds, hands=400):
    """Hero 'hero' = ev3g_debug at all six rotations of each develop ghost / house table. Ghost lineups exist for lineup-seeds 1-120 only,
    so deck seed s uses ghost lineup s-200; house lineups are a pure function of the deck seed."""
    from bench.runner import MatchSpec, dedupe_ids
    from bench.scenarios import lineup, load_registry
    scn, reg = scenarios(), load_registry(); hero = str((S2 / HERO_DIR).resolve()); specs = []
    for n in GHOST4 + HOUSE5:
        assert scn[n]["split"] == "develop"
        for seed in seeds:
            opp = [str((S2 / p).resolve()) for p in lineup(scn[n], seed - 200 if n in GHOST4 else seed, reg)]
            oids = dedupe_ids([Path(o).name for o in opp])
            for rot in range(6):
                specs.append(MatchSpec(bots=opp[:rot] + [hero] + opp[rot:], ids=oids[:rot] + ["hero"] + oids[rot:], seed=seed, hands=hands,
                                       match_id="bu_%s_s%d_r%d" % (n, seed, rot), tag={"table": n, "family": FAMILY[n], "seed": seed, "rot": rot, "hero": "hero"}))
    return specs


def wait_load(limit=24):
    while float(open("/proc/loadavg").read().split()[0]) >= limit:
        time.sleep(20)


# ---- hooked seed shim: the bench shim, plus a `_log_decision` hook on the loaded bot that reports the decision line and the equity-like locals
def esc(x): return x.replace('{', '{{').replace('}', '}}')


def hooked_shim_source(base, real_path):
    from bench.seedshim import SHIM_TEMPLATE
    t = SHIM_TEMPLATE
    a = '_seed_all("postimport")\n'
    assert t.count(a) == 1
    hook = a + '''
_XQ = {}
def _hook(state, branch, lv):
    f = sys._getframe(1)
    d = {"line": f.f_lineno, "func": f.f_code.co_name, "branch": str(branch)[:40]}
    for k, v in lv.items():
        if isinstance(v, (int, float)) and not isinstance(v, bool) and ("eq" in k or "odds" in k or "mdf" in k) and len(d) < 16:
            d[k] = round(float(v), 4)
    _XQ.clear(); _XQ.update(d)
_mod._log_decision = _hook
'''
    t = t.replace(a, a + esc(hook[len(a):]))
    b = '''    t0 = time.perf_counter()
    try:
        return _mod.decide(state)
    finally:'''
    assert t.count(b) == 1
    t = t.replace(b, esc('''    t0 = time.perf_counter()
    _XQ.clear()
    try:
        _r = _mod.decide(state)
        if isinstance(_r, dict):
            _r = dict(_r); _r["_xq"] = dict(_XQ)
        return _r
    finally:'''))
    return t.format(base=base, real_path=real_path)


# ---- equity vs the actual live cards
import eval7
CARDS = {c: eval7.Card(c) for c in (r + s for r in RK for s in "shdc")}


def _share(h, opps, board):
    hs = eval7.evaluate(h + board); tie = 1
    for o in opps:
        v = eval7.evaluate(o + board)
        if v > hs: return 0.0
        if v == hs: tie += 1
    return 1.0 / tie


def equity(hero, opps, board, seedtxt, nsamp=2500):
    """hero, opps[], board: lists of card strings. Exact if <=2 board cards to come, else nsamp boards (seeded from seedtxt, own Random)."""
    used = set(hero + board + [c for o in opps for c in o])
    rest = [CARDS[r + s] for r in RK for s in "shdc" if r + s not in used]
    h = [CARDS[c] for c in hero]; os_ = [[CARDS[c] for c in o] for o in opps]; b = [CARDS[c] for c in board]
    need = 5 - len(b)
    if need == 0: return _share(h, os_, b)
    if need <= 2:
        tot = n = 0
        for run in itertools.combinations(rest, need):
            tot += _share(h, os_, b + list(run)); n += 1
        return tot / n
    rng = random.Random(zlib.crc32(seedtxt.encode())); tot = 0.0
    for _ in range(nsamp): tot += _share(h, os_, b + rng.sample(rest, need))
    return tot / nsamp


# ---- future-value curve and the required equity it implies
HB = lambda h: min(7, h // 50)          # hand-number block of 50 (0..7), h = 0-based hand index
def sbucket(stack):                    # hero stack in big blinds
    bb = stack / BB
    return 0 if bb < 50 else 1 if bb < 150 else 2 if bb < 300 else 3
def nbucket(n): return 0 if n >= 5 else 1 if n >= 3 else 2     # players left (alive at hand start): 5-6 / 3-4 / 2


def fv_lookup(tab, h, stack, n):
    """F(h, stack, n): mean (final score - current stack) at the finest cell with >= 15 observations, else coarser (drop n, then stack), else pooled."""
    for key in (("c", HB(h), sbucket(stack), nbucket(n)), ("c2", HB(h), sbucket(stack)), ("c3", sbucket(stack)), ("c4",)):
        v = tab.get("|".join(map(str, key)))
        if v and v[1] >= 15: return v[0]
    return 0.0


def value(tab, h, x, n):
    return 0.0 if x <= 0 else x + fv_lookup(tab, h, x, n)


def required_eq(tab, h, n, S, c, P):
    """Equity at which committing c more chips (stack S, winnable pot P excluding c) breaks even against folding/the cautious alternative,
    valuing a stack x at x + F(h, x, n); losing leaves S-c (0 = out of the match)."""
    vf, vw, vl = value(tab, h, S, n), value(tab, h, S + P, n), value(tab, h, S - c, n)
    d = vw - vl
    return 1.0 if d <= 0 else min(1.0, max(0.0, (vf - vl) / d))


def price(c, P): return c / (P + c) if P + c > 0 else 1.0
