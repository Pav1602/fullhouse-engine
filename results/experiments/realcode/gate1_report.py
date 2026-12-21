import json, sys
from collections import Counter
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
rows = []
for arm in ("skb8", "ev2g", "twin"):
    for sc in ("validate_field", "validate_clones", "validate_strong_partial"):
        rid = "g1_%s_%s" % (arm, sc); p = S2 / "results/runs" / rid / "matches.jsonl"
        best = {}
        for l in p.read_text().splitlines():
            r = json.loads(l); t = r["spec"]["tag"]; k = (t["seed"], t["rot"])
            if k not in best or r["status"] == "ok": best[k] = r
        recs = list(best.values()); notok = [r for r in recs if r["status"] != "ok"]
        ok = [r for r in recs if r["status"] == "ok"]
        for r in ok: assert sum(r["chip_delta"].values()) == 0
        errs, tos = Counter(), Counter(); nmatch_err = 0; ms = []; mx = 0.0
        for r in ok:
            e = r.get("bot_errors", {}); a = False
            for b, v in e.items():
                if v: errs[b] += len(v); tos[b] += sum(1 for x in v if x == "timeout"); a = True
            nmatch_err += a; ms += r.get("hero_dec_ms") or []
            hd = (r.get("host_decision") or {}).get("hero"); mx = max(mx, hd["max_s"]) if hd else mx
        ms.sort(); p99 = ms[int(0.99 * (len(ms) - 1))] if ms else None
        cnt = Counter()
        for r in ok:
            x = (r.get("dbg") or {}).get("hero")
            if x:
                for k_, v in x["counts"].items():
                    if k_ in ("ev.fired", "evs.fired", "guard.free_check"): cnt[k_] += v
        rows.append((rid, len(recs), len(notok), [(r["spec"]["match_id"], r["detail"]) for r in notok][:2], nmatch_err, dict(errs), dict(tos), mx, p99, len(ms), dict(cnt)))
for r in rows: print(r)
