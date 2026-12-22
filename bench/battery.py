"""The standard five-leg battery for one candidate against one reference, behind the front door:
    python3 -m harness.cli compare --protocol battery REF/bot.py CAND/bot.py --legs own,exploiters,real6,real478,llm [--twin REF_log CAND_log] [--report-only] [--dry-run] --out DIR

Legs (definitions, seeds, line-ups, hero-id rules and the places where stored arms of known builds live are in bench/fields.json, keyed by the sha256 of bot.py):
  own        in-process  house, catalogue, stand-ins, two strong tables      (bench/ab.py: jobs, cache, runner, table; hero id "hero")
  exploiters in-process  18 exploiting bots, six-player and heads-up         (v3/cand1/exploiters/drive3.py one(); hero id "ev12a" in both arms)
  real6      container   six line-ups of real entrants' code, 6 rotations    (stored arm-B specs rebuilt by rule; hero id "ev12a_log")
  real478    container   478 stored match ids of real entrants' code         (spec source = stored arm B of base2/runs; hero id "ev12a")
  llm        container   three line-ups of model-written bots                (hero id "ev12a_log")
Every stored arm is READ in place by a small adapter (one per store layout); nothing is moved or rewritten. A leg runs only the matches that neither a store nor <out> has.
Container legs take results/cache/container.lock (holder pid and leg), wait while it is held or while `pgrep -c conmon` > 0, use 4 workers, retry failed matches (6 passes),
and look at the first 12 matches for hero errors and time-outs before the rest. Seeds and line-ups are fixed by the leg definition; --seeds overrides them with a warning.
Report: per leg, per group and pooled: reference and candidate BB/100, difference with a 95% bootstrap interval, matches in which the hero lost its stack, hero errors; plus one summary table.
The resampling unit differs per leg because each existing analysis used its own (see UNITS); the report prints the unit with every leg."""
import argparse
import collections
import importlib.util
import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

S2 = Path(__file__).resolve().parent.parent
ROOT = S2
EXP = S2 / "results" / "experiments"
PY = str(S2 / ".venv" / "bin" / "python")
FIELDS = S2 / "bench" / "fields.json"
LOCK_PATH = S2 / "results" / "cache" / "container.lock"
ALL_LEGS = ["own", "exploiters", "real6", "real478", "llm"]      # the standard battery
KNOWN_LEGS = ALL_LEGS + ["rivals", "exploiters3"]                   # "rivals", "exploiters3" are run only when asked for (--legs rivals / exploiters3)
# The eight DEVELOP rivals (pool/forecast): the only rival bots the rivals leg may seat. t02 t04 t07 t10, the held-back half, val/, sealed and TEST members are refused by name.
DEVELOP_RIVALS = ("t01_theory", "t03_rebuild", "t05_antiaggro", "t06_equity", "t08_tables", "t09_pressure", "t11_weekend_a", "t12_weekend_b")
CONTAINER_WORKERS = 4
LOAD_LIMIT = 26.0
UNITS = {"own": "seed (mean of its 6 rotations); per field 10000 draws seed 7, pooled = stratified 4000 draws seed 12345, equal weight per field within weak / strong (bench/ab.py analyse)",
         "exploiters": "seed (mean of its rotations or orders); per member 10000 draws seed 7, pooled = stratified 4000 draws seed 12345, equal weight per member (analyse3.py)",
         "real6": "seed (mean of 6 rotations, incomplete seeds dropped); per line-up 10000 draws seed 7, pooled = stratified 4000 draws seed 12345, equal weight per line-up (an_cand1.py)",
         "real478": "MATCH (each match its own cluster, not seed); per group 10000 draws seed 7, pooled = stratified 4000 draws seed 12345, equal weight per group (an_legB14.py)",
         "rivals": "seed (mean of 6 rotations, incomplete seeds dropped); per table type r0..r7 (6 seeds each) 10000 draws seed 7, pooled = stratified 4000 draws seed 12345, equal weight per table type (an_seed_paired as real6 / llm)",
         "exploiters3": "seed (mean of its rotations or orders); per member 10000 draws seed 7, pooled = stratified 4000 draws seed 12345, equal weight per member (as exploiters)",
         "llm": "seed (mean of 6 rotations, incomplete seeds dropped); per line-up 10000 draws seed 7, pooled = stratified 4000 draws seed 12345, equal weight per line-up (an_husky.py)"}


def S(*a):
    print(*a, flush=True)


def load_fields():
    return json.load(open(FIELDS))


# ---------------------------------------------------------------------------------------------- builds and seeds
def sha_of(bot_dir):
    import hashlib
    return hashlib.sha256((Path(bot_dir) / "bot.py").read_bytes()).hexdigest()


def resolve_build(path, F):
    """-> dict(dir, sha, canon (sha of the plain build a twin belongs to), name)"""
    from bench import ab
    d = ab.bot_dir(path)
    s = sha_of(d)
    b = F["builds"].get(s)
    canon = (b or {}).get("twin_of") or s
    name = F["builds"][canon]["name"] if canon in F["builds"] else Path(d).name
    return {"dir": d, "sha": s, "canon": canon, "name": name, "is_twin": bool(b and b.get("twin_of"))}


def seed_list(txt):
    from bench import ab
    out = []
    for part in str(txt).split(","):
        out += ab._rng(part)
    return out


def leg_seeds(leg, cfg, override):
    """Seeds of a leg: the leg definition, or the --seeds override (a string; warned about by the caller)."""
    if override:
        if leg == "own":
            return {"own": override}
        return {"*": seed_list(override)}
    s = cfg.get("seeds")
    if leg == "own":
        return {"own": s}
    if isinstance(s, dict):
        return {k: seed_list(v) for k, v in s.items()}
    return {"*": seed_list(s)} if s else {}


# ---------------------------------------------------------------------------------------------- the container lock
def pid_alive(pid):
    try:
        os.kill(int(pid), 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except (ValueError, OSError):
        return False
    return True


def conmon_count():
    r = subprocess.run(["pgrep", "-c", "conmon"], capture_output=True, text=True)
    return int(r.stdout.strip() or 0)


class ContainerLock:
    """Exclusive file lock {pid, leg, since}. acquire() waits while a live holder exists or while conmon_fn() > 0; a lock whose holder is dead is removed."""

    def __init__(self, leg, path=LOCK_PATH, poll=30.0, conmon_fn=conmon_count, sleep=time.sleep, log=S, pid=None):
        self.leg, self.path, self.poll, self.conmon_fn, self.sleep, self.log = leg, Path(path), poll, conmon_fn, sleep, log
        self.pid = pid or os.getpid()
        self.held = False

    def holder(self):
        try:
            return json.load(open(self.path))
        except FileNotFoundError:
            return None
        except Exception:
            return {"pid": -1, "leg": "unreadable lock file"}

    def try_acquire(self):
        h = self.holder()
        if h is not None:
            if h.get("pid") != -1 and not pid_alive(h.get("pid")):
                self.log("removing stale container lock of dead pid %s (%s)" % (h.get("pid"), h.get("leg")))
                try:
                    os.remove(self.path)
                except FileNotFoundError:
                    pass
            else:
                return "held by pid %s (%s)" % (h.get("pid"), h.get("leg"))
        n = self.conmon_fn()
        if n > 0:
            return "%d conmon processes running" % n
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            return "lock taken a moment ago"
        with os.fdopen(fd, "w") as f:
            json.dump({"pid": self.pid, "leg": self.leg, "since": time.strftime("%Y-%m-%d %H:%M:%S")}, f)
        self.held = True
        return None

    def acquire(self, max_wait=None):
        t0 = time.time()
        while True:
            why = self.try_acquire()
            if why is None:
                return True
            if max_wait is not None and time.time() - t0 >= max_wait:
                return False
            self.log("container not free for leg %s: %s" % (self.leg, why))
            self.sleep(self.poll)

    def release(self):
        if self.held:
            h = self.holder()
            if h and h.get("pid") == self.pid:
                os.remove(self.path)
            self.held = False

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, *a):
        self.release()


# ---------------------------------------------------------------------------------------------- adapters: stored records, read in place
def _rec_jsonl(r, hero):
    """one runner record (bench/runner.py matches.jsonl) -> normalised"""
    t = r["spec"]["tag"]
    errs = r["bot_errors"].get(hero) or []
    return {"chips": r["chip_delta"][hero], "final": r["final_stacks"][hero], "errs": len(errs), "timeouts": sum("timeout" in str(e) for e in errs),
            "seed": t.get("seed", r["spec"]["seed"]), "rot": t.get("rot"), "hands": r["n_hands_played"], "mid": r["spec"]["match_id"]}


def read_jsonl_store(folder, arm, hero, keyfn):
    """-> OrderedDict key -> rec, in file order; ok records of the arm only; a later record with the same key replaces the earlier one in place (as the existing analyses' dicts do)."""
    from bench import runs as RUNS
    out = collections.OrderedDict()
    for r in RUNS.read_records(folder):
        if r.get("status") != "ok" or r["spec"]["tag"].get("arm") != arm:
            continue
        out[keyfn(r)] = _rec_jsonl(r, hero)
    return out


def read_exploit_store(st, members, hero="ev12a"):
    """as analyse3.py: files in order, later rows replace earlier ones; the heads-up stage-2 rows of the base only fill gaps (setdefault)."""
    out = collections.OrderedDict()
    d = S2 / st["dir"]
    for fn in st["files"]:
        p = d / fn
        if not p.exists():
            continue
        for l in open(p):
            r = json.loads(l)
            if "failed" in r or r.get("arm") != st["arm"]:
                continue
            out[(r["phase"], r["member"], r["seed"], r["tag"])] = _rec_exploit(r, r["member"], hero)
    if st.get("stage2"):
        lo, hi = st["stage2_seeds"]
        for l in open(S2 / st["stage2"]):
            r = json.loads(l)
            if "failed" in r or hero not in (r["a"], r["b"]) or lo > r["seed"] or r["seed"] > hi:
                continue
            m = r["b"] if r["a"] == hero else r["a"]
            if m in members:
                out.setdefault(("hu", m, r["seed"], r["order"]), _rec_exploit(r, m, hero))
    return out


def _rec_exploit(r, m, hero):
    st = r["stacks"]
    return {"chips": st[hero] - 10000, "final": st[hero], "member_final": st.get(m), "errs": (r.get("errors") or {}).get(hero, 0) or 0, "timeouts": 0, "seed": r["seed"], "hands": r.get("n_hands")}


def read_fresh_jsonl_exploit(path, members, hero="ev12a"):
    out = collections.OrderedDict()
    if Path(path).exists():
        for l in open(path):
            r = json.loads(l)
            if "failed" not in r:
                out[(r["phase"], r["member"], r["seed"], r["tag"])] = _rec_exploit(r, r["member"], hero)
    return out


def _ab_rec(d):
    return {"chips": d["final"] - 10000, "final": d["final"], "errs": d["errs"], "timeouts": 0, "seed": d["seed"], "hands": d["hands"]}


# ---------------------------------------------------------------------------------------------- leg model: universe, coverage, load, run
class Leg:
    def __init__(self, name, F, seeds_override=None, out=None):
        self.name, self.F, self.cfg = name, F, F["legs"][name]
        self.override = seeds_override
        self.out = (Path(out) / "legs" / name) if out else None
        self.kind = self.cfg["kind"]
        self.seeds = leg_seeds(name, self.cfg, seeds_override)
        self._universe = None

    # ---- the match universe: key -> unit dict (group, seed, rot, ...)
    def universe(self):
        if self._universe is None:
            self._universe = getattr(self, "_u_" + {"own": "own", "exploiters": "exploit", "exploiters3": "exploit", "real6": "lineups", "llm": "lineups", "real478": "478", "rivals": "rivals"}[self.name])()
        return self._universe

    def _u_own(self):
        from bench import ab
        subs = ab.parse_fields(",".join(self.cfg["fields"]))
        seedmap = ab.parse_seeds(self.seeds["own"])
        self.subs, self.seedmap = subs, seedmap
        dummy = str(S2 / "results/experiments/base2/ev12a")
        jobs = ab.build_jobs(dummy, dummy, subs, seedmap, self.cfg["rotations"], self.cfg["hands"], "/nonexistent", self.cfg["hero_id"])
        return collections.OrderedDict((j["match_id"], {"group": j["field"], "seed": j["seed"]}) for j in jobs if j["arm"] == "A")

    def _drive3(self):
        if not hasattr(self, "_d3"):
            self._d3 = load_drive3()
        return self._d3

    def _u_exploit(self):
        d3 = self._drive3()
        u = collections.OrderedDict()
        for phase in ("six", "hu"):
            seeds = self.seeds.get(phase) or self.seeds.get("*")
            mem = [m for m in members_of(self, d3) if phase in self.cfg.get("member_phases", {}).get(m, ("six", "hu"))]
            for j in (d3.make_jobs(mem, phase, seeds, ["R"]) if mem else []):
                u[(j["phase"], j["member"], j["seed"], j["tag"])] = {"group": (j["phase"], j["member"]), "seed": j["seed"], "job": j}
        return u

    def _u_lineups(self):
        u = collections.OrderedDict()
        seeds = self.seeds["*"]
        for lu in self.cfg["lineups"]:
            for sd in seeds:
                for rot in range(self.cfg["rotations"]):
                    u[(lu, sd, rot)] = {"group": lu, "seed": sd, "rot": rot}
        return u

    def _u_rivals(self):
        """Tables of the hero plus five of the eight develop rivals. Table type r<k>, k = (seed - cycle_base) mod 8: the cycle rivals k..k+4 (mod 8), the v_rivals rule of results/gate3/tools/run_arm.py rival_lineup
        extended from one cycle rival to five; seat order by the Gate 2 shuffle. Key (r<k>, seed, rot); the hero is inserted at seat rot."""
        u = collections.OrderedDict()
        for sd in self.seeds["*"]:
            g = "r%d" % ((sd - self.cfg["cycle_base"]) % len(self.cfg["cycle"]))
            for rot in range(self.cfg["rotations"]):
                u[(g, sd, rot)] = {"group": g, "seed": sd, "rot": rot}
        return u

    def _u_478(self):
        jobs = json.load(open(S2 / self.cfg["jobs"]))
        u = collections.OrderedDict()
        dirs = [tuple(x) for x in self.cfg["dirs"]]
        lu_of = {src: lu for lu, src in dirs}
        order = {src: i for i, (lu, src) in enumerate(dirs)}
        for src, arm, mid in jobs:
            u[(src, mid)] = {"group": lu_of[src], "src": src, "dirorder": order[src]}
        return u

    # ---- stored and fresh records
    def stored(self, canon):
        """-> (OrderedDict key->rec restricted to the universe, [store descriptions])"""
        U = self.universe()
        out = collections.OrderedDict()
        desc = []
        for st in self.cfg["stored"].get(canon, []):
            recs = self._read_store(st)
            n = 0
            for k, v in recs.items():
                if k in U and k not in out:
                    out[k] = v; n += 1
            desc.append("%s (%d)" % (st.get("path") or st.get("dir"), n))
        return out, desc

    def _read_store(self, st):
        lay = st["layout"]
        if lay == "ab_records":
            from bench import ab
            return collections.OrderedDict((m, _ab_rec(d)) for m, d in ab.load_folder(S2 / st["path"], self.cfg["hero_id"]).items())
        if lay == "exploit_jsonl":
            return read_exploit_store(st, self._drive3().MEMBERS, self.cfg["hero_id"])
        out = collections.OrderedDict()
        if lay == "jsonl":
            for lu in self.cfg["lineups"]:
                out.update(read_jsonl_store(S2 / st["path"].format(lineup=lu), st["arm"], st["hero"], lambda r, lu=lu: (lu, r["spec"]["tag"]["seed"], r["spec"]["tag"]["rot"])))
            return out
        if lay == "jsonl_src":
            srcs = sorted({u["src"] for u in self.universe().values()})
            if "{src}" in st["path"]:
                for src in srcs:
                    out.update(read_jsonl_store(S2 / st["path"].format(src=src), st["arm"], st["hero"], lambda r, src=src: (src, r["spec"]["match_id"])))
            else:
                out.update(read_jsonl_store(S2 / st["path"], st["arm"], st["hero"], lambda r: (r["spec"]["tag"]["src"], r["spec"]["match_id"])))
            return out
        raise SystemExit("unknown store layout " + lay)

    def fresh(self, arm):
        """records of this battery's own runs in <out>, arm 'R' (reference) or 'C' (candidate)"""
        out = collections.OrderedDict()
        if self.out is None or not self.out.exists():
            return out
        U = self.universe()
        if self.name == "own":
            from bench import ab
            f = self.out / "runs" / ("A" if arm == "R" else "B")
            if f.is_dir():
                for m, d in ab.load_folder(f, self.cfg["hero_id"]).items():
                    if m in U:
                        out[m] = _ab_rec(d)
            return out
        if self.name in ("exploiters", "exploiters3"):
            out = read_fresh_jsonl_exploit(self.out / ("res_%s.jsonl" % arm), self._drive3().MEMBERS, self.cfg["hero_id"])
            return collections.OrderedDict((k, v) for k, v in out.items() if k in U)
        hero = self.cfg["hero_id"]
        base = self.out / "runs"
        if not base.exists():
            return out
        for rd in sorted(base.iterdir()):
            if not rd.name.startswith(arm + "_"):
                continue
            if self.name == "real478":
                recs = read_jsonl_store(rd, arm, hero, lambda r: (r["spec"]["tag"]["src"], r["spec"]["match_id"]))
            else:
                recs = read_jsonl_store(rd, arm, hero, lambda r: (r["spec"]["tag"]["src"], r["spec"]["tag"]["seed"], r["spec"]["tag"]["rot"]))
            for k, v in recs.items():
                if k in U:
                    out[k] = v
        return out

    def arm(self, which, build):
        """merged records of one arm (stored first, then this battery's own runs for the keys storage lacks) and a coverage dict"""
        U = self.universe()
        st, desc = self.stored(build["canon"])
        fr = self.fresh(which)
        merged = collections.OrderedDict(st)
        nf = 0
        for k, v in fr.items():
            if k not in merged:
                merged[k] = v; nf += 1
        return merged, {"universe": len(U), "stored": len(st), "fresh": nf, "to_run": len(U) - len(merged), "stores": desc}


def load_drive3():
    p = EXP / "v3/cand1/exploiters/drive3.py"
    spec = importlib.util.spec_from_file_location("drive3_battery", p)
    m = importlib.util.module_from_spec(spec)
    sys.modules["drive3_battery"] = m
    spec.loader.exec_module(m)
    for k, v in load_fields()["legs"].get("exploiters3", {}).get("member_paths", {}).items():       # the round-3 red-team bots (develop exploiters): id -> folder, registry entries in pool/registry.json
        m.MEM[k] = str(S2 / v)
    return m


def members_of(leg, d3):
    """the members of an exploiters-type leg: the 18 of drive3 for 'exploiters', the leg's own list for 'exploiters3'"""
    return list(leg.cfg["members_list"]) if leg.cfg.get("members_list") else list(d3.MEMBERS)


# ---------------------------------------------------------------------------------------------- analyses (one per existing analysis; same resampling, same orders)
def _fm(t, d=2):
    return ("%%+.%df [%%+.%df, %%+.%df]" % (d, d, d)) % t if t is not None else "n/a"


def _row(group, **kw):
    r = {"group": group, "matches": 0, "clusters": 0, "ref": None, "cand": None, "diff": None, "lost_ref": 0, "lost_cand": 0, "errs_ref": 0, "errs_cand": 0, "pooled": False}
    r.update(kw)
    return r


def _common(R, C):
    ks = set(R) & set(C)
    return collections.OrderedDict((k, v) for k, v in R.items() if k in ks), collections.OrderedDict((k, v) for k, v in C.items() if k in ks)


def an_ab(leg, R, C):
    from bench import ab
    A = {k: v for k, v in R.items()}
    B = {k: v for k, v in C.items()}
    txt, summ = ab.analyse(A, B, leg.subs, label="own")
    rows = []
    for f, r in summ["rows"].items():
        rows.append(_row(f, matches=r["matches"], clusters=r["seeds"], ref=r["A"], cand=r["B"], diff=r["diff"], lost_ref=r["broke_A"], lost_cand=r["broke_B"],
                         errs_ref=sum(A[m]["errs"] for m in A if ab.field_of(m) == f and m in B), errs_cand=sum(B[m]["errs"] for m in B if ab.field_of(m) == f and m in A)))
    for g, r in summ["pooled"].items():
        rows.append(_row("pooled " + g, matches=r["matches"], ref=r["A"], cand=r["B"], diff=r["diff"], lost_ref=r["broke_A"], lost_cand=r["broke_B"], pooled=True,
                         errs_ref=sum(x["errs_ref"] for x in rows if x["group"] in r["fields"]), errs_cand=sum(x["errs_cand"] for x in rows if x["group"] in r["fields"])))
    return rows


def an_seed_paired(leg, R, C):
    """an_cand1.py (real6) / an_husky.py (llm): ST.paired(cand, ref, cluster = seed, scale 400, cluster_size 6, drop incomplete), levels over complete seeds."""
    from harness import stats as ST
    cfg = leg.cfg
    nrot = cfg["rotations"]
    per = lambda arm, g: collections.OrderedDict(((k[1], k[2]), v["chips"]) for k, v in arm.items() if k[0] == g)
    cnt = lambda arm, g, f: sum(f(v) for k, v in arm.items() if k[0] == g)

    def lvl(arm, g):
        D = per(arm, g)
        seeds = sorted({k[0] for k in D}) if cfg["level_order"] == "sorted" else {k[0] for k in D}
        return ST.bootstrap_ci([statistics.fmean(D[(sd, r)] for r in range(nrot)) / 400 for sd in seeds if all((sd, r) in D for r in range(nrot))], 10000, 7)
    rows, cv, lv = [], {}, {"R": {}, "C": {}}
    lost = {"R": {}, "C": {}}
    errs = {"R": {}, "C": {}}
    for g in cfg["lineups"]:
        if not per(C, g) or not per(R, g):
            continue
        p = ST.paired(per(C, g), per(R, g), cluster=lambda k: k[0], scale=400, cluster_size=nrot, on_incomplete="drop", n_boot=10000, seed=7)
        cv[g] = list(p["cluster_values"].values())
        for a, arm in (("R", R), ("C", C)):
            lv[a][g] = [statistics.fmean(v for k, v in per(arm, g).items() if k[0] == sd) / 400 for sd in sorted({k[0] for k in per(arm, g)})]
            lost[a][g] = cnt(arm, g, lambda v: v["final"] == 0)
            errs[a][g] = cnt(arm, g, lambda v: v["errs"])
        rows.append(_row(g, matches=len(per(C, g)), clusters=p["n_clusters"], ref=lvl(R, g), cand=lvl(C, g), diff=(p["mean"], p["lo"], p["hi"]),
                         lost_ref=lost["R"][g], lost_cand=lost["C"][g], errs_ref=errs["R"][g], errs_cand=errs["C"][g]))
    for name, Ls in cfg["pools"].items():
        Ls = [x for x in Ls if x in cv]
        if not Ls:
            continue
        f = lambda D: ST.stratified_bootstrap_ci({k: D[k] for k in Ls}, 4000, 12345)
        rows.append(_row(name, matches=sum(len(per(C, g)) for g in Ls), ref=f(lv["R"]), cand=f(lv["C"]), diff=f(cv), pooled=True,
                         lost_ref=sum(lost["R"][g] for g in Ls), lost_cand=sum(lost["C"][g] for g in Ls), errs_ref=sum(errs["R"][g] for g in Ls), errs_cand=sum(errs["C"][g] for g in Ls)))
    return rows


def an_exploiters(leg, R, C):
    """analyse3.py stat(): per member and phase, cluster = seed; pooled equal weight per member."""
    from harness import stats as ST
    d3 = leg._drive3()
    rows = []
    for phase, name in (("six", "six-player"), ("hu", "heads-up")):
        ok = {}
        for m in members_of(leg, d3):
            ks = sorted(k for k in R if k[0] == phase and k[1] == m and k in C)
            if not ks:
                continue
            ser = {a: collections.defaultdict(list) for a in ("hb", "hc")}
            lost = [0, 0]; errs = [0, 0]
            for k in ks:
                ser["hb"][k[2]].append(R[k]["chips"] / 400); ser["hc"][k[2]].append(C[k]["chips"] / 400)
                lost[0] += R[k]["final"] == 0; lost[1] += C[k]["final"] == 0
                errs[0] += R[k]["errs"]; errs[1] += C[k]["errs"]
            f = lambda d: [statistics.fmean(v) for _, v in sorted(d.items())]
            sb, sc = f(ser["hb"]), f(ser["hc"])
            dd = [y - x for x, y in zip(sb, sc)]
            ok[m] = {"n": len(ks), "d": dd, "base": statistics.fmean(sb), "cand": statistics.fmean(sc), "lost": lost, "errs": errs, "diff": ST.bootstrap_ci(dd, 10000, 7)}
            rows.append(_row("%s %s" % (name, m), matches=len(ks), clusters=len(sb), ref=(ok[m]["base"], None, None), cand=(ok[m]["cand"], None, None), diff=ok[m]["diff"],
                             lost_ref=lost[0], lost_cand=lost[1], errs_ref=errs[0], errs_cand=errs[1]))
        if ok:
            pooled = ST.stratified_bootstrap_ci({m: s["d"] for m, s in ok.items()}, 4000, 12345)
            rows.append(_row("pooled %s, %d members, equal weight" % (name, len(ok)), matches=sum(s["n"] for s in ok.values()),
                             ref=(statistics.fmean(s["base"] for s in ok.values()), None, None), cand=(statistics.fmean(s["cand"] for s in ok.values()), None, None), diff=pooled, pooled=True,
                             lost_ref=sum(s["lost"][0] for s in ok.values()), lost_cand=sum(s["lost"][1] for s in ok.values()),
                             errs_ref=sum(s["errs"][0] for s in ok.values()), errs_cand=sum(s["errs"][1] for s in ok.values())))
    return rows


def an_match(leg, R, C):
    """an_legB14.py: the unit is the MATCH; pairs in stored-folder order (dir order, then seed, rot)."""
    from harness import stats as ST
    cfg = leg.cfg
    U = leg.universe()
    keys = sorted((k for k in R if k in C), key=lambda k: (U[k]["dirorder"], R[k]["seed"], R[k]["rot"]))
    rows, G = [], collections.OrderedDict()
    for lu in cfg["group_order"]:
        ks = [k for k in keys if U[k]["group"] == lu]
        if not ks:
            continue
        G[lu] = [(C[k]["chips"] - R[k]["chips"]) / 400.0 for k in ks]
        rows.append(_row(lu, matches=len(ks), clusters=len(ks), ref=(statistics.fmean(R[k]["chips"] for k in ks) / 400, None, None), cand=(statistics.fmean(C[k]["chips"] for k in ks) / 400, None, None),
                         diff=ST.bootstrap_ci(G[lu], 10000, 7), lost_ref=sum(R[k]["final"] == 0 for k in ks), lost_cand=sum(C[k]["final"] == 0 for k in ks),
                         errs_ref=sum(R[k]["errs"] for k in ks), errs_cand=sum(C[k]["errs"] for k in ks)))
    if G:
        rows.append(_row("pooled (equal weight per group)", matches=len(keys), diff=ST.stratified_bootstrap_ci(G, 4000, 12345), pooled=True,
                         lost_ref=sum(R[k]["final"] == 0 for k in keys), lost_cand=sum(C[k]["final"] == 0 for k in keys),
                         errs_ref=sum(R[k]["errs"] for k in keys), errs_cand=sum(C[k]["errs"] for k in keys)))
    return rows


ANALYSES = {"own": an_ab, "exploiters": an_exploiters, "exploiters3": an_exploiters, "real6": an_seed_paired, "llm": an_seed_paired, "real478": an_match, "rivals": an_seed_paired}


def analyse_leg(leg, R, C):
    R, C = _common(R, C)
    if not R:
        return []
    return ANALYSES[leg.name](leg, R, C)


# ---------------------------------------------------------------------------------------------- report
def table(rows):
    hdr = ["| group | matches | ref BB/100 | cand BB/100 | diff (cand - ref) 95% | lost stack ref / cand | hero errors ref / cand |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        lv = lambda t: ("%+.1f [%+.1f, %+.1f]" % t) if t and t[1] is not None else (("%+.1f" % t[0]) if t else "")
        hdr.append("| %s%s | %d | %s | %s | %s | %d / %d | %d / %d |" % ("**" if r["pooled"] else "", r["group"] + ("**" if r["pooled"] else ""), r["matches"], lv(r["ref"]), lv(r["cand"]),
                                                                       ("**%s**" % _fm(r["diff"])) if r["pooled"] else _fm(r["diff"]), r["lost_ref"], r["lost_cand"], r["errs_ref"], r["errs_cand"]))
    return "\n".join(hdr)


def summary_row(rows):
    """the row that stands for the leg: the last pooled row (pooled all / pooled weak+strong are both listed in the leg table)"""
    pooled = [r for r in rows if r["pooled"]]
    return pooled


def report(results, ref, cand, covs):
    out = ["# Battery: candidate %s against reference %s" % (cand["name"], ref["name"]),
           "reference sha256 %s; candidate sha256 %s. Difference = candidate minus reference; BB/100 = hero chips / 400 hands; intervals are 95%% percentile bootstraps (unit per leg below).\n" % (ref["canon"][:16], cand["canon"][:16])]
    summ = ["| leg | row | matches | ref BB/100 | cand BB/100 | diff (cand - ref) 95% | lost stack ref / cand | hero errors ref / cand | worst group (diff) |", "|---|---|---|---|---|---|---|---|---|"]
    for name, rows in results.items():
        out += ["## Leg %s" % name, "Resampling unit: %s." % UNITS[name], ("Coverage: " + json.dumps(covs.get(name))) if covs.get(name) else "", table(rows) if rows else "(no paired matches)", ""]
        groups = [r for r in rows if not r["pooled"] and r["diff"] and r["diff"][0] == r["diff"][0]]
        w = min(groups, key=lambda r: r["diff"][0]) if groups else None
        for r in summary_row(rows):
            lv = lambda t: ("%+.1f" % t[0]) if t else ""
            summ.append("| %s | %s | %d | %s | %s | **%s** | %d / %d | %d / %d | %s |" % (name, r["group"], r["matches"], lv(r["ref"]), lv(r["cand"]), _fm(r["diff"]), r["lost_ref"], r["lost_cand"], r["errs_ref"], r["errs_cand"],
                                                                                       ("%s %s" % (w["group"], _fm(w["diff"], 1))) if w else ""))
    out = out[:2] + ["## Summary across legs", "\n".join(summ), "(units differ: seeds in own, exploiters, real6, llm; matches in real478)\n"] + out[2:]
    return "\n".join(out)


# ---------------------------------------------------------------------------------------------- running
def load1():
    return float(open("/proc/loadavg").read().split()[0])


def run_own(leg, ref, cand, twin, workers, todo_R, todo_C, use_cache=True):
    from bench import ab
    ab_out = leg.out
    ab_out.mkdir(parents=True, exist_ok=True)
    jobs = ab.build_jobs(ref["dir"], cand["dir"], leg.subs, leg.seedmap, leg.cfg["rotations"], leg.cfg["hands"], ab_out, leg.cfg["hero_id"], twin)
    jobs = [j for j in jobs if j["match_id"] in (todo_R if j["arm"] == "A" else todo_C)]
    for j in jobs:
        j["orig_bots"] = list(j["bots"])
    S("own: %d jobs (ref %d, cand %d)" % (len(jobs), len(todo_R), len(todo_C)))
    if not jobs:
        return []
    return ab.run_batch(jobs, min(workers, ab.MAX_WORKERS), use_cache=use_cache)     # the A/B command's cap (14); was 4


def run_exploiters(leg, ref, cand, workers, todo_R, todo_C):
    d3 = leg._drive3()
    leg.out.mkdir(parents=True, exist_ok=True)
    tmp = leg.out / "tmp"; tmp.mkdir(exist_ok=True)
    armpaths = {"R": ref["dir"], "C": cand["dir"]}
    jobs = []
    for arm, todo in (("R", todo_R), ("C", todo_C)):
        for k in todo:
            j = dict(leg.universe()[k]["job"], arm=arm)
            jobs.append(dict(j, tmpdir=str(tmp), armpaths=armpaths))
    S("exploiters: %d jobs" % len(jobs))
    from concurrent.futures import ThreadPoolExecutor
    import threading
    lock = threading.Lock()
    env = dict(os.environ, PYTHONHASHSEED="0", PYTHONPATH=str(S2), OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
    failed = []

    def go(j):
        while load1() >= LOAD_LIMIT:
            time.sleep(20)
        r = subprocess.run(["nice", "-n", "10", PY, "-m", "bench.battery", "--job-exploit", json.dumps(j)], env=env, capture_output=True, text=True, cwd=str(S2))
        line = [l for l in r.stdout.splitlines() if l.startswith("RESULT ")]
        with lock, open(leg.out / ("res_%s.jsonl" % j["arm"]), "a") as f:
            if r.returncode == 0 and line:
                f.write(line[-1][7:] + "\n")
            else:
                failed.append(j["mid"]); f.write(json.dumps({"key": d3.key(j), "failed": r.stderr[-500:]}) + "\n")
    from bench import ab
    with ThreadPoolExecutor(min(workers, ab.MAX_WORKERS)) as ex:     # the A/B command's cap (14); was 4
        list(ex.map(go, jobs))
    return failed


def job_exploit_main(job):
    d3 = load_drive3()
    d3.ARM.update(job["armpaths"])
    d3.one(job)


# ---- container legs
def rival_table(cfg, seed):
    """five opponent folders (relative to the repo) of one rivals-leg seed; refuses any bot that is not one of the eight develop rivals"""
    import hashlib
    import random
    cyc = cfg["cycle"]
    for n in cyc:
        if n not in DEVELOP_RIVALS:
            raise SystemExit("REFUSED: %r is not one of the eight develop rivals %s" % (n, list(DEVELOP_RIVALS)))
    k = (seed - cfg["cycle_base"]) % len(cyc)
    t = [cyc[(k + i) % len(cyc)] for i in range(5)]
    random.Random(int(hashlib.sha256(("forecast_val_v1|%d" % seed).encode()).hexdigest()[:8], 16)).shuffle(t)
    return [cfg["root"] + "/" + n for n in t]


def build_specs(leg, hero_dir, arm, keys, forbid=True):
    """MatchSpecs of one arm for the given keys, hero folder = hero_dir. Same seating, ids, seeds, flags as the stored arm-B specs (proved by tests/test_battery.py against the stored records)."""
    from bench.runner import MatchSpec
    from bench import ab
    cfg = leg.cfg
    hid = cfg["hero_id"]
    specs = []
    if leg.name == "real478":
        want = set(keys)
        seen = set()
        for src in sorted({k[0] for k in want}):
            for d in __import__("bench.runs", fromlist=["x"]).read_records(S2 / cfg["spec_source"].format(src=src)):
                sp = d["spec"]; k = (src, sp["match_id"])
                if k not in want or d["status"] != "ok" or sp["tag"].get("arm") != cfg["spec_arm"] or k in seen:
                    continue
                seen.add(k)
                h = sp["tag"]["hero"]
                bots = [str(hero_dir) if Path(b).name == h else b for b in sp["bots"]]
                assert sum(Path(b).name == h for b in sp["bots"]) == 1
                if forbid:
                    ab.check_forbidden(bots)
                specs.append(MatchSpec(bots=bots, seed=sp["seed"], hands=sp["hands"], match_id=sp["match_id"], tag=dict(sp["tag"], arm=arm, src=src), shim=sp["shim"], ids=sp["ids"],
                                       engine=sp["engine"], stable_decks=sp["stable_decks"], start_stacks=sp["start_stacks"]))
        return specs
    fl = cfg["flags"]
    for (lu, sd, rot) in keys:
        opp = rival_table(cfg, sd) if leg.name == "rivals" else cfg["lineups"][lu]
        if len(opp) == 6:
            seats = list(opp); seats[rot] = None
        else:
            seats = opp[:rot] + [None] + opp[rot:]
        bots = [str(hero_dir) if b is None else str(S2 / b) for b in seats]
        ids = [hid if b is None else Path(b).name for b in seats]
        assert len(bots) == 6 and len(set(ids)) == 6
        if forbid:
            ab.check_forbidden(bots[:])
        mid = {"real6": "cmp_t0_s%d_r%d", "rivals": "rv_s%d_r%d"}.get(leg.name, "hk_s%d_r%d") % (sd, rot)
        tag = {"arm": arm, "table": 0, "rot": rot, "hero": hid, "seed": sd, "src": lu}
        specs.append(MatchSpec(bots=bots, seed=sd, hands=cfg["hands"], match_id=mid, tag=tag, shim=fl["shim"], ids=ids, engine=fl["engine"], stable_decks=fl["stable_decks"], start_stacks=fl["start_stacks"]))
    return specs


def _patch_pool_worker():
    from bench import runner as R
    bu = EXP / "base2/bust/worker.py"

    def _ensure(self):
        if self.proc is None or self.proc.poll() is not None:
            env = {**self.env, "BENCH_POOL_LABEL": self.label, "BENCH_POOL_SHIM": str(self.run_dir / ("shim_" + self.label))}
            self.log = open(self.run_dir / ("poolworker_%s.log" % self.label), "a")
            self.proc = subprocess.Popen([sys.executable, str(bu)], cwd=str(S2), env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log, text=True, start_new_session=True)
            self.seq = 0
    R._PoolSlot._ensure = _ensure
    return R


def run_container_leg(leg, ref, cand, twin, todo_R, todo_C, passes=6, log=S):
    """Takes the container lock for the whole leg. Per arm and line-up: the first 12 matches are run and checked (status ok, no hero error or time-out), then the rest; failed matches are retried."""
    hero = leg.cfg["hero_id"]
    workers = int(leg.cfg.get("workers", CONTAINER_WORKERS))     # a leg may set its own count (rivals: 8 after the step-0 check of v3/rivals)
    leg.out.mkdir(parents=True, exist_ok=True)
    with ContainerLock(leg.name) as lk:
        log("container lock taken for leg %s (pid %d)" % (leg.name, os.getpid()))
        while load1() >= LOAD_LIMIT:
            time.sleep(30)
        os.environ.update({"PYTHONHASHSEED": "0", "BOT_CPUS": "0.5", "BENCH_SLOTS": str(workers), "PYTHONDONTWRITEBYTECODE": "1", "BASE2_HERO": hero})
        os.environ.pop("ACTION_TIMEOUT", None); os.environ.pop("EV11_LOG", None)
        if twin:
            os.environ["BUST_LOG"] = "1"
        else:
            os.environ.pop("BUST_LOG", None)
        os.environ["PATH"] = str(S2 / "bench/container") + os.pathsep + os.environ["PATH"]
        R = _patch_pool_worker()
        R.RUNS_ROOT = leg.out / "runs"
        for arm, build, todo in (("R", ref, todo_R), ("C", cand, todo_C)):
            if not todo:
                continue
            hero_dir = (twin[0] if arm == "R" else twin[1]) if twin else build["dir"]
            by_lu = collections.OrderedDict()
            for k in todo:
                by_lu.setdefault(leg.universe()[k]["group"], []).append(k)
            for lu, keys in by_lu.items():
                os.environ["BUST_OUT"] = str(leg.out / "data" / arm / lu)
                specs = build_specs(leg, hero_dir, arm, keys)
                rid = "%s_%s" % (arm, lu)
                first = R.run_specs(specs[:12], run_id=rid, workers=workers, mode="docker-pool", progress=False)
                bad = [r["spec"]["match_id"] for r in first if r["status"] != "ok" or r["bot_errors"].get(hero)]
                if bad:
                    raise SystemExit("first-12 check FAILED on %s %s (status not ok, hero error or time-out): %s" % (arm, lu, bad[:5]))
                log("%s %s first 12 ok, no hero errors" % (arm, lu))
                for p in range(passes):
                    recs = R.run_specs(specs, run_id=rid, workers=workers, mode="docker-pool", progress=False)
                    badm = [r["spec"]["match_id"] for r in recs if r["status"] != "ok"]
                    log("%s %s pass %d ok %d failed %d" % (arm, lu, p + 1, len(recs) - len(badm), len(badm)))
                    if not badm:
                        break
                    time.sleep(45)
                else:
                    raise SystemExit("matches still failing after %d passes: %s" % (passes, badm[:5]))


# ---------------------------------------------------------------------------------------------- front door
def cli_main(args):
    try:
        import numpy  # noqa: F401
    except ImportError:
        env = dict(os.environ, PYTHONHASHSEED="0", PYTHONPATH=str(ROOT) + os.pathsep + os.environ.get("PYTHONPATH", ""))
        os.execve(PY, [PY, "-m", "harness.cli"] + sys.argv[1:], env)
    for p in (str(ROOT), str(S2)):
        if p not in sys.path:
            sys.path.insert(0, p)
    F = load_fields()
    legs = [x for x in (args.legs or ",".join(ALL_LEGS)).split(",") if x]
    for x in legs:
        if x not in KNOWN_LEGS:
            raise SystemExit("REFUSED: unknown leg %r (%s)" % (x, ", ".join(KNOWN_LEGS)))
    if not args.bot_a or not args.bot_b:
        raise SystemExit("REFUSED: give the reference and the candidate (bot.py paths or folders)")
    ref, cand = resolve_build(args.bot_a, F), resolve_build(args.bot_b, F)
    twin = [Path(__import__("bench.ab", fromlist=["x"]).bot_dir(t)).as_posix() for t in args.twin] if args.twin else None
    override = args.seeds if isinstance(args.seeds, str) else None
    if override:
        S("WARNING: --seeds %s overrides the leg definitions; results are no longer comparable with earlier batteries and stored arms will not cover them (real478 ignores it)." % override)
    if not args.report_only and not args.dry_run and not args.out:
        raise SystemExit("REFUSED: --out <dir> is required")
    out = Path(args.out).resolve() if args.out else None
    if out and not args.dry_run:
        out.mkdir(parents=True, exist_ok=True)
    S("reference %s (sha256 %s%s)\ncandidate %s (sha256 %s%s)%s" % (ref["name"], ref["sha"][:16], ", twin of a known build" if ref["is_twin"] else "", cand["name"], cand["sha"][:16],
                                                                      ", twin of a known build" if cand["is_twin"] else "", ("\ntwins: %s" % twin) if twin else ""))
    objs = {n: Leg(n, F, override if n != "real478" else None, out) for n in legs}
    state = {}
    for n, lg in objs.items():
        R, cr = lg.arm("R", ref)
        C, cc = lg.arm("C", cand)
        state[n] = (R, C, cr, cc)
    if args.dry_run:
        for n, lg in objs.items():
            R, C, cr, cc = state[n]
            S("\nleg %s (%s): %d matches per arm" % (n, lg.kind + (", %d workers, container lock" % int(lg.cfg.get("workers", CONTAINER_WORKERS)) if lg.kind == "container" else ", at most 14 workers"), cr["universe"]))
            for lab, nm, c in (("reference", ref["name"], cr), ("candidate", cand["name"], cc)):
                S("  %-9s %-10s from storage %4d%s, in %s %4d, would run %4d" % (lab, nm, c["stored"], (" [" + "; ".join(c["stores"]) + "]") if c["stores"] else "", "out", c["fresh"], c["to_run"]))
            if n == "own" and not twin:
                S("  (own: jobs found in the ab result cache are read from it, not run)")
        S("\ndry run: nothing was run")
        return
    covs = {}
    if not args.report_only:
        order = [n for n in legs if objs[n].kind == "inprocess"] + [n for n in legs if objs[n].kind == "container"]
        for n in order:
            lg = objs[n]
            R, C, cr, cc = state[n]
            todoR = [k for k in lg.universe() if k not in R]
            todoC = [k for k in lg.universe() if k not in C]
            if not todoR and not todoC:
                S("leg %s: everything is stored, nothing to run" % n)
                continue
            S("leg %s: running %d reference and %d candidate matches" % (n, len(todoR), len(todoC)))
            if n == "own":
                run_own(lg, ref, cand, twin, args.workers, set(todoR), set(todoC))
            elif n in ("exploiters", "exploiters3"):
                run_exploiters(lg, ref, cand, args.workers, todoR, todoC)
            else:
                run_container_leg(lg, ref, cand, twin, todoR, todoC)
    results = collections.OrderedDict()
    for n in legs:
        lg = objs[n]
        R, cr = lg.arm("R", ref)
        C, cc = lg.arm("C", cand)
        covs[n] = {"ref": {k: cr[k] for k in ("universe", "stored", "fresh", "to_run")}, "cand": {k: cc[k] for k in ("universe", "stored", "fresh", "to_run")}}
        results[n] = analyse_leg(lg, R, C)
    txt = report(results, ref, cand, covs)
    print(txt)
    if out:
        (out / "BATTERY.md").write_text(txt + "\n")
        (out / "battery.json").write_text(json.dumps({"ref": ref, "cand": cand, "legs": results, "coverage": covs}, indent=1, default=str))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="internal worker: --job-exploit JSON runs one exploiter match")
    ap.add_argument("--job-exploit")
    a = ap.parse_args()
    if a.job_exploit:
        sys.path.insert(0, str(S2))
        job_exploit_main(json.loads(a.job_exploit))
