"""From raw/*.json.gz (record runs) build: matches.jsonl (one row per match), fatal.jsonl (one row per fatal hand), fv.json (future-value curve, pooled + per family + seed-parity cross-fit).
Fatal hand = hero's stack falls by >= half of its hand-start stack, or to zero. Crossing decision = the hero's first action in that hand after which its chips in the hand exceed 25% of its hand-start stack.
Usage: classify.py [RAWDIR=raw]"""
import gzip, json, sys, glob, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *
raw = Path(sys.argv[1] if len(sys.argv) > 1 else BUST / "raw"); outp = BUST
Q = 0.25


def module_of(dec):
    ks = sorted(k for k in dec["dbg"] if "." not in k)      # feature counters (fired(name)); the dotted keys are trackers and diagnostics
    xq = dec.get("xq") or {}
    base = "L%s %s" % (xq.get("line"), xq.get("func"))
    return base, ks


def crossing(h):
    for d in h["dec"]:
        if d["kind"] is not None and d["a"] > 0 and d["cum"] > Q * d["S0"]:
            return d
    return None


def main():
    files = sorted(glob.glob(str(raw / "*.json.gz")))
    mrows, frows = [], []
    fvobs = []       # (family, seed, h, stack, n, future)
    for f in files:
        m = json.load(gzip.open(f)); hero = m["hero"]; tag = m["tag"]; fin = m["final_stacks"][hero]
        hero_start_hands = 0; bust_hand = None
        for h in m["hands"]:
            if hero not in h["alive"]: continue
            S0 = h["start"][hero]; hero_start_hands += 1; hn = h["n"]
            fvobs.append((tag["family"], tag["seed"], hn, S0, len(h["alive"]), fin - S0, m["match_id"]))
            end = h["final"].get(hero, 0); lost = S0 - end
            busted = end == 0
            if busted: bust_hand = hn
            if not (busted or lost >= 0.5 * S0): continue
            d = crossing(h)
            others = [h["start"][b] for b in h["alive"] if b != hero]
            row = {"mid": m["match_id"], "table": tag["table"], "family": tag["family"], "seed": tag["seed"], "rot": tag["rot"], "hand": hn, "hid": h["hid"], "n_alive": len(h["alive"]),
                   "S0": S0, "S0_bb": S0 / BB, "eff_bb": min(S0, max(others)) / BB if others else None, "lost": lost, "bust": busted, "net": end - S0, "showdown": h["showdown"]}
            if d is None:
                row["cls"] = "no_decision"; row["street"] = None
            else:
                typ = "call" if d["kind"] == "call" else ("bet" if d["owed"] == 0 else "raise")
                row.update(street=d["street"], typ=typ, cls="%s %s" % (d["street"], typ), k=d["k"], act=d["act"], amt=d["amt"], a=d["a"], owed=d["owed"], pot=d["pot"], stack=d["stack"], cum=d["cum"],
                           cross_bb=d["cum"] / BB, p_true=d.get("p_true"), P_eff=d.get("P_eff"), P_raise=d.get("P_raise"), n_live=d["n_live"], opps_all_in=d["pot_all_in_opps"])
                P = d["P_eff"] if typ == "call" else d["P_raise"]
                row["need"] = price(d["a"], P)
                xq = d.get("xq") or {}
                row["bot_eq"] = xq.get("eq"); row["xq"] = xq
                base, ks = module_of(d); row["base_line"] = base; row["fired"] = ks
                row["module"] = ",".join(ks) if ks else base
                row["reply"] = d["reply"]
            frows.append(row)
        mrows.append({"mid": m["match_id"], "table": tag["table"], "family": tag["family"], "seed": tag["seed"], "rot": tag["rot"], "final": fin, "score": fin - 10000, "bust": fin == 0, "bust_hand": bust_hand,
                      "hands_dealt": hero_start_hands, "n_hands": m["n_hands"], "errors": len(m["bot_errors"].get("hero", []))})
    with open(outp / "matches.jsonl", "w") as fo:
        for r in mrows: fo.write(json.dumps(r) + "\n")
    with open(outp / "fatal.jsonl", "w") as fo:
        for r in frows: fo.write(json.dumps(r) + "\n")
    # future-value curve: mean (final score - stack at hand start) for hands where hero still has chips
    def agg(obs):
        t = collections.defaultdict(lambda: [0.0, 0])
        for fam, seed, hn, S, n, fut, _m in obs:
            for key in (("c", HB(hn), sbucket(S), nbucket(n)), ("c2", HB(hn), sbucket(S)), ("c3", sbucket(S)), ("c4",)):
                e = t["|".join(map(str, key))]; e[0] += fut; e[1] += 1
        return {k: [v[0] / v[1], v[1]] for k, v in t.items()}
    fv = {"pooled": agg(fvobs), "ghost": agg([o for o in fvobs if o[0] == "ghost"]), "house": agg([o for o in fvobs if o[0] == "house"]),
          "by_seed": {str(p): agg([o for o in fvobs if o[1] % 2 != p]) for p in (0, 1)}}     # table used for a match of seed parity p is built from the other parity
    json.dump(fv, open(outp / "fv.json", "w"))
    with open(outp / "fvobs.jsonl", "w") as fo:
        for o in fvobs: fo.write(json.dumps(o) + "\n")
    print(len(mrows), "matches", len(frows), "fatal hands", sum(r["bust"] for r in frows), "busts")


main()
