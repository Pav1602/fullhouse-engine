"""Task 1: failure signatures in the real season 1 logs.  Run: .venv/bin/python -I tools/real_analysis/fail_signatures.py
Writes results/real_analysis/fail_bots.csv, fail_events.csv and prints the summary."""
import os, sys, csv, pickle
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from collections import Counter, defaultdict
from tools.real_analysis.fail_common import decision_rows, mark_dead, OUT
from tools.real_analysis.eg_common import load_all

rows, meta = decision_rows()
mark_dead(rows)
pickle.dump(rows, open(os.path.join(os.environ.get("FAIL_CACHE", "/tmp"), "fail_rows.pkl"), "wb"))
dec, ff, ffn, nfree = Counter(), Counter(), Counter(), Counter()
name = {}
for r in rows:
    b = r["bot"]
    name.setdefault(b, r["name"])
    dec[b] += 1
    if r["free"]:
        nfree[b] += 1
        if r["action"] == "fold":
            ff[b] += 1
            if not r["dead"]:
                ffn[b] += 1
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "fail_bots.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["bot_id", "name", "decisions", "free_spots", "free_folds", "per_1000_dec", "free_folds_outside_dead_span"])
    for b in sorted(dec, key=lambda b: -ff[b] / dec[b]):
        w.writerow([b, name[b], dec[b], nfree[b], ff[b], round(1000 * ff[b] / dec[b], 3), ffn[b]])
with open(os.path.join(OUT, "fail_events.csv"), "w", newline="") as fh:
    keys = ["src", "mid", "bot", "name", "hand", "idx", "street", "pos", "n_seated", "n_live", "n_oth_allin", "lone",
            "spr", "pot", "stack", "invested", "last_kind", "last_sz", "dead"]
    w = csv.writer(fh)
    w.writerow(keys)
    for r in rows:
        if r["free"] and r["action"] == "fold":
            w.writerow([round(r[k], 3) if isinstance(r[k], float) else r[k] for k in keys])

print(meta, "bots", len(dec), "decisions", len(rows))
ever = [b for b in dec if ff[b] > 0]
print("bots with >=1 free-check fold:", len(ever), "of", len(dec), f"({100*len(ever)/len(dec):.1f}%)")
for T in (1, 100, 300, 1000):
    pool = [b for b in dec if dec[b] >= T]
    e = [b for b in pool if ff[b] > 0]
    a1 = [b for b in pool if 1000 * ff[b] / dec[b] > 1]
    print(f"bots with >= {T} decisions: {len(pool)}; ever: {len(e)} ({100*len(e)/len(pool):.1f}%); >1 per 1000: {len(a1)} ({100*len(a1)/len(pool):.1f}%)")
print("pooled rate per 1000 decisions:", round(1000 * sum(ff.values()) / sum(dec.values()), 2),
      " per 1000 free spots:", round(1000 * sum(ff.values()) / sum(nfree.values()), 2))
import statistics as st
rates = sorted(1000 * ff[b] / dec[b] for b in ever)
print("per-bot rate among bots that ever do it: median", round(st.median(rates), 2), "quartiles", [round(x, 2) for x in st.quantiles(rates, n=4)], "max", round(rates[-1], 1))
print("bots by rate band (per 1000 decisions) among bots with >=100 decisions:",
      {k: sum(1 for b in dec if dec[b] >= 100 and lo <= 1000 * ff[b] / dec[b] < hi) for k, (lo, hi) in
       {"0": (0, 1e-9), "(0,1]": (1e-9, 1.0000001), "(1,10]": (1.0000001, 10), "(10,50]": (10, 50), ">50": (50, 1e9)}.items()})
dead_entries = {(r["mid"], r["bot"]) for r in rows if r["dead"]}
print("dead-seat entries:", len(dead_entries), "bots", len({b for _, b in dead_entries}), "free folds inside dead spans",
      sum(1 for r in rows if r["dead"] and r["free"] and r["action"] == "fold"), "outside", sum(ffn.values()))
print("bots whose free folds are all in dead spans:", sum(1 for b in ever if ffn[b] == 0), "; bots with >=1 outside:", sum(1 for b in ever if ffn[b] > 0))
print("\nOUR BOTS")
for r in rows:
    if r["ours"] and r["free"] and r["action"] == "fold":
        print("  ", r["name"], r["bot"][:8], "match", r["mid"][:8], "hand", r["hand"], "street", r["street"], "pos", r["pos"],
              "seated", r["n_seated"], "live", r["n_live"], "oth_allin", r["n_oth_allin"], "pot", r["pot"], "stack", r["stack"])
for nm, pre in (("IveyBot", "9fa3d814"), ("skantbot8", "695ec11e")):
    b = next(b for b in dec if b.startswith(pre))
    print(nm, "decisions", dec[b], "free spots", nfree[b], "free folds", ff[b])

# Other signatures (all hands incl. those with reconstruction issues; converted-reply counts)
R = load_all()
sig = Counter(); sigbots = defaultdict(set)
tot_dec = 0
for m in R:
    if len(m["meta"]["bots"]) != 6:
        continue
    for h in m["hands"]:
        tot_dec += len(h.acts)
        for a in h.acts:
            if a.stack_before <= 0 and a.action != "small_blind":
                sig["actor_already_all_in"] += 1; sigbots["actor_already_all_in"].add(a.bot_id)
        for n in h.notes:
            k = n.rsplit("_i", 1)[0]
            if k in ("check_facing_bet", "raise_when_not_reopened", "all_in_player_asked_to_act"):
                sig[k] += 1
        for i in h.issues:
            if i.startswith("call_nothing_to_call"):
                sig["call_with_nothing_owed"] += 1
print("\nOther signatures, 6-seat matches, all hands:", dict(sig), "decisions", tot_dec)
