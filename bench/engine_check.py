"""Run the same seeded matches on the 2026 and the 2027 engine, audit what bots send versus what the engine applies.

  .venv/bin/python -m bench.engine_check --hands 400 --seeds 6 --workers 6 --out results/bench_v2/engine_check.json

Table: skantbot8 + the five organiser reference bots; match k (seed k) puts skantbot8 in seat (k-1) % 6. Subprocess mode,
bots seeded by seedshim (so both engines see identical random numbers at identical decision points).
Audit: a driver-side subclass of PokerEngine records (raw action from the bot, action the engine applied, can_raise in the
request). Nothing in engine/ or sandbox/ is edited.
"""
import argparse
import json
import multiprocessing as mp
import os
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

from . import S2_ROOT
from .runner import ENGINE_2027_ROOT

REFS = ["aggressor", "mathematician", "ref_bot_2", "shark", "template"]


def _match(args):
    engine, seed, hands = args
    os.environ["USE_DOCKER"] = "false"
    os.environ["PYTHONHASHSEED"] = "0"
    sys.path.insert(0, str(S2_ROOT))
    if engine == "2027":
        sys.path.insert(0, str(ENGINE_2027_ROOT))
    import sandbox.match as M
    from .seedshim import make_shim
    names = list(REFS)
    names.insert((seed - 1) % 6, "skantbot8")
    base = M.PokerEngine
    audit = Counter()
    samples = []

    class Audited(base):
        def start_hand(self):
            st = super().start_hand()
            self._st = st
            return st

        def apply_action(self, seat, raw):
            st = getattr(self, "_st", {})
            bot = self.players[seat].bot_id
            res = super().apply_action(seat, raw)
            applied = self.action_log[-1]["action"]
            asked = str(raw.get("action", "fold")).lower().strip() if isinstance(raw, dict) else "<non-dict>"
            if asked != applied:
                k = "%s:%s->%s" % (bot, asked, applied)
                audit[k] += 1
                if len(samples) < 12:
                    samples.append({"hand": self.hand_id, "bot": bot, "raw": raw, "applied": self.action_log[-1],
                                    "can_raise": st.get("can_raise"), "owed": st.get("amount_owed"), "can_check": st.get("can_check")})
            if st.get("can_raise") is False and asked in ("raise", "all_in"):
                audit["%s:%s_when_can_raise_false" % (bot, asked)] += 1
            self._st = res
            return res

    M.PokerEngine = Audited
    tmp = Path(tempfile.mkdtemp(prefix="engchk_"))
    try:
        paths = {}
        for n in names:
            paths[n] = str(make_shim(str(S2_ROOT / "bots" / n), n, seed, tmp, copy_real=False))
        res = M.run_match("echk_s%d" % seed, paths, n_hands=hands, seed=seed)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    prev = {b: 10000 for b in names}
    net = {b: [] for b in names}
    for h in res["hands"]:
        for b in names:
            if b in h["final_stacks"]:
                net[b].append(h["final_stacks"][b] - prev[b]); prev[b] = h["final_stacks"][b]
            else:
                net[b].append(0)
    return {"engine": engine, "seed": seed, "names": names, "n_hands": res["n_hands"], "chip_delta": res["chip_delta"],
            "bot_errors": res["bot_errors"], "audit": dict(audit), "audit_samples": samples, "net": net,
            "showdowns": sum(1 for h in res["hands"] if h.get("showdown")),
            "total_chips": sum(res["final_stacks"].values())}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--hands", type=int, default=400)
    ap.add_argument("--seeds", type=int, default=6)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--out", default=str(S2_ROOT / "results/bench_v2/engine_check.json"))
    a = ap.parse_args(argv)
    jobs = [(e, s, a.hands) for s in range(1, a.seeds + 1) for e in ("2026", "2027")]
    with mp.get_context("spawn").Pool(min(a.workers, 8), maxtasksperchild=1) as p:
        out = p.map(_match, jobs, chunksize=1)
    by = {(r["engine"], r["seed"]): r for r in out}
    rows = []
    for s in range(1, a.seeds + 1):
        x, y = by[("2026", s)], by[("2027", s)]
        n = min(x["n_hands"], y["n_hands"])
        same = [all(x["net"][b][h] == y["net"][b][h] for b in x["names"]) for h in range(n)]
        first = next((h for h, v in enumerate(same) if not v), None)
        rows.append({"seed": s, "skantbot8_seat": (s - 1) % 6, "hands_2026": x["n_hands"], "hands_2027": y["n_hands"],
                     "hands_identical_result": sum(same), "compared": n, "first_divergence_hand": first,
                     "skantbot8_delta_2026": x["chip_delta"]["skantbot8"], "skantbot8_delta_2027": y["chip_delta"]["skantbot8"],
                     "errors_2026": {b: e for b, e in x["bot_errors"].items() if e}, "errors_2027": {b: e for b, e in y["bot_errors"].items() if e},
                     "chips_conserved": x["total_chips"] == 60000 and y["total_chips"] == 60000})
    rep = {"hands": a.hands, "rows": rows,
           "audit_2026": dict(sum((Counter(r["audit"]) for r in out if r["engine"] == "2026"), Counter())),
           "audit_2027": dict(sum((Counter(r["audit"]) for r in out if r["engine"] == "2027"), Counter())),
           "audit_samples_2026": [x for r in out if r["engine"] == "2026" for x in r["audit_samples"]][:12],
           "audit_samples_2027": [x for r in out if r["engine"] == "2027" for x in r["audit_samples"]][:12]}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(rep, indent=1))
    print(json.dumps({k: v for k, v in rep.items() if not k.startswith("audit_samples")}, indent=1))


if __name__ == "__main__":
    main()
