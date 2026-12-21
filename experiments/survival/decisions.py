"""Extract every hero CALL/FOLD that faces a bet and, had it been called, would leave the hero less than a quarter of its hand-start stack
(S - c < 0.25 * S0; all-ins included), from the logged re-runs in results/experiments/survival/raw. Adds exact equity vs the actual opponent cards,
the bot's own equity estimate (replay of the real bundle, in order, through the seed shim), and the realised result.
Usage: decisions.py [procs=3]   -> results/experiments/survival/decisions.jsonl, matches.jsonl  (nice yourself).
Definitions
  closing   : the hero action is the last event of its betting round (next event is a street start or the end of the hand).
  terminal  : closing AND (street == river OR hero all-in after the call OR every other live opponent is all-in): no further betting can change the pot,
              so equity vs the actual live cards is the whole story. Non-terminal (flop/turn, chips behind on both sides) are COUNTED and excluded from pricing.
  P_eff     : pot hero can win = sum over all players of min(chips in, hero chips in after the call) - c  (side pots above the hero's cap removed).
  p         : hero share (ties split) vs the actual live opponents' cards: exact enumeration if <=2 cards to come, else 20,000 boards (seeded)."""
import gzip, itertools, json, os, random, sys, zlib, importlib.util
from pathlib import Path
from multiprocessing import Pool
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2))
import eval7
from bench.decks import deal
from bench.seedshim import base_seed
RK = "23456789TJQKA"
RAW = S2 / "results/experiments/survival/raw"
ARMDIR = {"base": "bots/variants/base_flags_off", "ev2": "bots/variants/ev2"}
NSAMP = 20000
CARDS = {c: eval7.Card(c) for c in (r + s for r in RK for s in "shdc")}

def share_vs(hero, opps, board5):
    hs = eval7.evaluate([CARDS[c] for c in hero + board5]); tie = 1
    for o in opps:
        os_ = eval7.evaluate([CARDS[c] for c in o + board5])
        if os_ > hs: return 0.0
        if os_ == hs: tie += 1
    return 1.0 / tie

def equity(hero, opps, board, rng):
    used = set(hero + board + [c for o in opps for c in o])
    rest = [r + s for r in RK for s in "shdc" if r + s not in used]
    need = 5 - len(board)
    if need <= 2:
        tot = 0.0; n = 0
        for run in itertools.combinations(rest, need):
            tot += share_vs(hero, opps, board + list(run)); n += 1
        return tot / n, "exact"
    tot = 0.0
    for _ in range(NSAMP):
        tot += share_vs(hero, opps, board + rng.sample(rest, need))
    return tot / NSAMP, "mc%d" % NSAMP

KEYN = ("eq", "equity", "required_eq", "pot_odds", "eq_vs_random", "eq_raw", "eq_call")
def make_hook(cap):
    def hook(state, branch, lv):
        f = sys._getframe(1)
        d = {"line": f.f_lineno, "func": f.f_code.co_name, "branch": branch}
        for k, v in lv.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool) and (k in KEYN or "eq" in k or "odds" in k):
                d[k] = round(float(v), 4)
        cap.append(d)
    return hook

def replay(arm, raw, last_hand_id):
    """Feed the hero's recorded action_requests in order through the real bundle with the shim's seeding; capture the decision-site locals."""
    import numpy as np
    spec = importlib.util.spec_from_file_location("bot_" + arm + str(os.getpid()), str(S2 / ARMDIR[arm] / "bot.py"))
    mod = importlib.util.module_from_spec(spec)
    base = base_seed(raw["seed"], raw["hero"])
    def seed_all(tag):
        s = zlib.crc32((str(base) + "|" + tag).encode()) & 0xFFFFFFFF
        random.seed(s); np.random.seed(s)
    seed_all("import"); spec.loader.exec_module(mod); seed_all("postimport")
    cap = []; mod._log_decision = make_hook(cap)
    try: mod.decide({"type": "warmup"})
    except Exception: pass
    out = {}
    for hid, lst in raw["hero_states"].items():
        for k, (st, rec) in enumerate(lst):
            seed_all("%s|%s|%d" % (st.get("hand_id"), st.get("street"), len(st.get("action_log") or [])))
            cap.clear()
            r = mod.decide(json.loads(json.dumps(st)))
            same = (r.get("action") == rec.get("action") and int(r.get("amount") or 0) == int(rec.get("amount") or 0))
            out[(hid, k)] = {"same": same, "cap": list(cap), "rep": {a: r.get(a) for a in ("action", "amount")}}
        if hid == last_hand_id: break
    return out

def process(f):
    raw = json.load(gzip.open(f)); arm = Path(f).name.split("__")[0]
    hero = raw["hero"]; tag = raw["tag"]; table = tag["table"]; grp = "ref" if table == 5 else "house"
    rows = []; hands_dealt = 0
    cand = []        # (hand_idx, k, info)
    hid_of = {}
    for hi, h in enumerate(raw["hands"]):
        if hero not in h["alive"]: continue
        hands_dealt += 1
        hid = "%s_h%04d" % (raw["match_id"], h["n"])
        sts = raw["hero_states"].get(hid)
        if sts is None: continue
        ids = h["alive"]; hs = ids.index(hero); ev = h["ev"]
        hev = [i for i, e in enumerate(ev) if e[0] == "a" and e[1] == hs]
        if len(hev) != len(sts):
            rows.append({"error": "event/state mismatch", "hid": hid, "ne": len(hev), "ns": len(sts)}); continue
        S0 = h["start"][hero]
        for k, ((st, rec), ei) in enumerate(zip(sts, hev)):
            owed = st["amount_owed"]; S = st["your_stack"]
            if owed <= 0: continue
            act = rec.get("action") if isinstance(rec, dict) else None
            if act == "fold": kind = "fold"
            elif act == "call" or (act == "all_in" and S <= owed): kind = "call"
            else: continue
            c = min(owed, S)
            if S - c >= 0.25 * S0: continue
            nxt = ev[ei + 1][0] if ei + 1 < len(ev) else "end"
            if nxt not in ("s", "end"): continue                       # not closing
            cand.append((hi, k, hid, st, rec, kind, c, S, S0, nxt, ei))
    if not cand: return {"rows": rows, "match": {"mid": raw["match_id"], "arm": arm, "grp": grp, "table": table, "seed": raw["seed"], "rot": tag["rot"], "hands_dealt": hands_dealt, "n_hands": len(raw["hands"])}}
    rep = replay(arm, raw, max(c[2] for c in cand))
    rng = random.Random(zlib.crc32(raw["match_id"].encode()))
    for (hi, k, hid, st, rec, kind, c, S, S0, nxt, ei) in cand:
        h = raw["hands"][hi]; ids = h["alive"]; n = len(ids)
        d = deal(raw["seed"], h["n"], n)
        hole = {b: d["hole"][i] for i, b in enumerate(ids)}
        board = list(st["community_cards"])
        pl = {p["bot_id"]: p for p in st["players"]}
        live = [b for b in ids if b != hero and not pl[b]["is_folded"]]
        inv = {b: h["start"][b] - pl[b]["stack"] for b in ids if b != hero}
        inv_h = S0 - S; cap_ = inv_h + c
        win_total = cap_ + sum(min(v, cap_) for v in inv.values())
        P_eff = win_total - c
        P_raw = st["pot"]
        all_opp_in = all(pl[b]["stack"] == 0 or pl[b].get("is_all_in") for b in live)
        terminal = (st["street"] == "river") or (S - c == 0) or all_opp_in
        row = {"arm": arm, "grp": grp, "table": table, "seed": raw["seed"], "rot": tag["rot"], "mid": raw["match_id"], "hand": h["n"], "n_alive": n,
               "street": st["street"], "kind": kind, "S": S, "S0": S0, "c": c, "P_eff": P_eff, "P_raw": P_raw, "owed": st["amount_owed"], "n_opp": len(live),
               "terminal": terminal, "hero_net": h["final"][hero] - h["start"][hero], "hole": hole[hero], "board": board,
               "stack_hand_start_cum": S0, "opp_hole": [hole[b] for b in live]}
        if terminal and live:
            p, how = equity(hole[hero], [hole[b] for b in live], board, rng)
            row["p"] = p; row["p_how"] = how
            row["cf_share"] = share_vs(hole[hero], [hole[b] for b in live], d["board"])        # outcome if called, actual full board, nobody folds
        r = rep.get((hid, k))
        if r:
            row["replay_same"] = r["same"]; row["bot_est"] = r["cap"][-1] if r["cap"] else None
        rows.append(row)
    return {"rows": rows, "match": {"mid": raw["match_id"], "arm": arm, "grp": grp, "table": table, "seed": raw["seed"], "rot": tag["rot"], "hands_dealt": hands_dealt, "n_hands": len(raw["hands"])}}

if __name__ == "__main__":
    P = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    files = sorted(str(p) for p in RAW.glob("*.json.gz"))
    print(len(files), "matches", file=sys.stderr)
    out = S2 / "results/experiments/survival"
    with Pool(P) as pool, open(out / "decisions.jsonl", "w") as fd, open(out / "matches.jsonl", "w") as fm:
        for i, res in enumerate(pool.imap_unordered(process, files, chunksize=1)):
            for r in res["rows"]: fd.write(json.dumps(r) + "\n")
            fm.write(json.dumps(res["match"]) + "\n")
            if i % 40 == 0: print(i, file=sys.stderr, flush=True)
