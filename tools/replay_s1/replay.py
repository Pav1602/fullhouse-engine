"""Replay real season-1 matches through skantbot8 under two message regimes.

A: official sandbox only (action requests; never hand_complete).
B: old harness (A plus a hand_complete broadcast after every hand).

Usage (3.10 venv):
  season2-handoff/.venv/bin/python -I tools/replay_s1/replay.py --bot BOT.py --out out.json \
        [--hand-id-fmt H1] [--call-unknown] [--rng-probe]
"""
import argparse
import importlib.util
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import recon  # noqa: E402

_N = [0]


def load_bot(path):
    _N[0] += 1
    spec = importlib.util.spec_from_file_location("skbot_%d" % _N[0], path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def call(mod, state):
    t = time.perf_counter()
    raw = mod.decide(json.loads(json.dumps(state)))
    return raw, time.perf_counter() - t


def run(bot_path, fmt, call_unknown, rng_probe):
    matches = recon.load_matches()
    out = []
    meta = dict(matches_total=len(matches), matches_used=0, hands_used=0, decisions_total=0,
                decisions_known=0, recon_problems=[], matches_empty=0)
    for mid, (f, d) in matches.items():
        r = recon.reconstruct_match(mid, d, fmt)
        meta["recon_problems"] += [(mid[:8],) + tuple(p) for p in r["problems"]]
        if not r["hands"]:
            if r["ours"]:
                meta["matches_empty"] += 1
            continue
        for bot in r["ours"]:
            meta["matches_used"] += 1
            meta["hands_used"] += len(r["hands"])
            modA, modB = load_bot(bot_path), load_bot(bot_path)
            # warm-up message, as the official match.py sends before hand 1
            for m in (modA, modB):
                m.decide({"type": "warmup"})
            for h in r["hands"]:
                for dec in h["decisions"]:
                    if dec["our_bot"] != bot:
                        continue
                    meta["decisions_total"] += 1
                    if not dec["known_cards"] and not call_unknown:
                        continue
                    if dec["known_cards"]:
                        meta["decisions_known"] += 1
                    st = dec["state"]
                    ra, ta = call(modA, st)
                    rb, tb = call(modB, st)
                    va = recon.validate_raw(ra, st)
                    vb = recon.validate_raw(rb, st)
                    rec = dict(match=mid, bot=recon.OURS[bot], hand=h["hand_num"], street=st["street"],
                               known=dec["known_cards"], can_check=st["can_check"], owed=st["amount_owed"],
                               pot=st["pot"], n_players=len(h["alive"]), real=list(dec["real"]),
                               A_raw=ra, B_raw=rb, A=list(va), B=list(vb),
                               tA=round(ta, 4), tB=round(tb, 4))
                    if rng_probe and dec["known_cards"]:
                        st2 = dict(st, hand_id=st["hand_id"] + "~probe")
                        r2, _ = call(modA, st2)
                        rec["A_rng_sensitive"] = list(recon.validate_raw(r2, st2)) != list(va)
                    out.append(rec)
                if h["complete"] is not None:
                    # B only: old harness broadcast to every alive bot after each hand
                    modB.decide(json.loads(json.dumps(h["complete"])))
            # opponent-model fingerprint at end of match (B should be populated, A empty)
            meta.setdefault("model_size", []).append(
                (mid[:8], recon.OURS[bot], len(modA.OPPONENTS), len(modB.OPPONENTS),
                 sum(p.n_obs["vpip"] for p in modB.OPPONENTS.values())))
    return out, meta


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--bot", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--hand-id-fmt", default="H1")
    ap.add_argument("--call-unknown", action="store_true")
    ap.add_argument("--rng-probe", action="store_true")
    a = ap.parse_args()
    out, meta = run(a.bot, a.hand_id_fmt, a.call_unknown, a.rng_probe)
    json.dump(dict(meta=meta, decisions=out), open(a.out, "w"), sort_keys=True)
    print("decisions", len(out), json.dumps({k: v for k, v in meta.items() if k not in ("recon_problems", "model_size")}))
