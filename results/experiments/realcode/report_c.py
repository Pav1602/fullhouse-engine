"""Batch C: crude probes vs base, seeds 1-12. usage: report_c.py strong|field|both  -> report_c_<scn>.md/.json and attempts_<probe>.csv"""
import csv, json, sys
from collections import Counter
from arc import *
PROBES = ["float", "value_big", "cbet_small", "stab", "cbet_big", "barrel", "raise_bet", "squeeze", "fourbet", "isolate", "steal", "steal_all", "reraise", "bb_defend"]
FLAG = {"reraise": "probe_reraise"}
SEEDS = set(range(1, 13))
def probe_stats(recs, p, seeds):
    d = by_seed(recs, seeds); ms = [r for v in d.values() for r in v.values()]
    hh = sum(hero_hands(r) for r in ms); c = Counter(); resp = Counter(); fires = 0
    for r in ms:
        x = (r.get("dbg") or {}).get("hero") or {}
        c.update({k: v for k, v in x.get("counts", {}).items() if k == FLAG.get(p, p)})
        for a in r.get("atlas", []):
            if FLAG.get(p, p) in a.get("feats", []):
                fires += 1
                for b, act in a.get("resp", []): resp[act] += 1
    n = sum(resp.values())
    return {"fires_per100": 100.0 * c[FLAG.get(p, p)] / hh if hh else None, "fires": c[FLAG.get(p, p)], "opp_fold": resp["fold"] / n if n else None,
            "opp_call": resp["call"] / n if n else None, "opp_raise": (resp["raise"] + resp["all_in"]) / n if n else None, "bust": bust(recs, seeds)}
def run(scn, plist):
    base = load("base", scn); rows = []
    for p in plist:
        a = load("c_" + p, scn)
        if not a: continue
        d, n, cm = diff(a, base, SEEDS); st = probe_stats(a, p, set(cm)); ig = integrity(a)
        rows.append((p, d, n, st, bust(base, set(cm)), ig))
    return rows
def md(scn, rows):
    L = ["| probe | seeds | diff BB/100 [95%] | fires /100 hero hands | opp fold / call / raise (all responses after firing) | bust probe / base | failed matches | matches with any bot_errors entry |", "|---|---|---|---|---|---|---|---|"]
    for p, d, n, st, bb_, ig in rows:
        f = lambda x: "-" if x is None else "%.0f%%" % (100 * x)
        L.append("| %s | %d | %s | %.1f | %s / %s / %s | %.2f / %.2f | %d | %d |" % (p, n, fmt(d), st["fires_per100"] or 0, f(st["opp_fold"]), f(st["opp_call"]), f(st["opp_raise"]), st["bust"], bb_, ig["failed"], ig["with_error"]))
    return "\n".join(L)
def csvs(plist):
    cols = ["scenario", "match", "seed", "rot", "hand_num", "probe", "street", "hole", "board", "pot", "owed", "put_in", "our", "our_amount", "base", "hero_seat", "target_seat", "target_bot", "target_amount", "n_live", "n_players", "live_others", "net", "showdown"]
    out = {}
    for p in plist:
        n = 0; fl = FLAG.get(p, p)
        with open("attempts_%s.csv" % p, "w", newline="") as f:
            w = csv.writer(f); w.writerow(cols)
            for scn in ("develop_strong", "develop_field"):
                for r in load("c_" + p, scn):
                    if r["status"] != "ok": continue
                    t = r["spec"]["tag"]
                    for x in r.get("fire", []):
                        if fl not in x["probes"]: continue
                        ta = x.get("target_aggressor") or {}
                        w.writerow([scn, r["spec"]["match_id"], t["seed"], t["rot"], x["hand_num"], fl, x["street"], " ".join(x["hole"] or []), " ".join(x["board"] or []), x["pot"], x["owed"], x["put_in"], x["our"], x["our_amount"], x["base"], x["hero_seat"], ta.get("seat"), ta.get("bot"), ta.get("amount"), x["n_live"], x["n_players"], json.dumps(x["live_others"]), x["net"], int(x["showdown"])]); n += 1
        out[p] = n
    return out
if __name__ == "__main__":
    w = sys.argv[1]; res = {}
    for scn in (("develop_strong",) if w == "strong" else ("develop_field",) if w == "field" else ("develop_strong", "develop_field")):
        rows = run(scn, PROBES); res[scn] = md(scn, rows); print(scn); print(res[scn])
        json.dump([(r[0], r[1], r[2], r[3]) for r in rows], open("report_c_%s.json" % scn, "w"), default=str)
    print(csvs(PROBES))
