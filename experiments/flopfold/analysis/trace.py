import json, collections
R = [json.loads(l) for l in open("enriched_cf.jsonl")]
F = [r for r in R if r["street"] == "flop" and r["decision"] == "fold" and r.get("eq_bettor") is not None and r["table"] != "ref"]
def pick(pred):
    c = [r for r in F if pred(r)]
    return c[len(c) // 3] if c else None
sel = [
 ("nothing vs RFI narrowed to medium", pick(lambda r: r["hero_class"] == "nothing" and r["info"].get("base_src") == "rfi" and r["info"].get("strength") == "medium" and r["eq"] < 0.06)),
 ("mid/bottom pair, paired board -> strong tier", pick(lambda r: r["hero_class"] == "mid_bottom_pair" and r["info"].get("strength") == "strong" and r["info"].get("pf_raises") == 1)),
 ("draw vs RFI medium", pick(lambda r: r["hero_class"] == "draw" and r["info"].get("base_src") == "rfi" and r["info"].get("strength") == "medium" and r["eq_bettor"] > r["pot_odds"])),
 ("BB/SB defender range, ace high", pick(lambda r: r["info"].get("base_src") == "bb_sb_defend" and r["hero_class"] == "ace_high")),
 ("top pair, buffer-only fold (est >= pot odds)", pick(lambda r: r["hero_class"] in ("top_pair", "mid_bottom_pair") and r["eq"] >= r["pot_odds"] and r["info"].get("strength") in ("medium", "none"))),
]
for name, r in sel:
    if r is None: print(name, "NONE"); continue
    ad = r["assumed_dist"]; vr = r["v_range"]
    top = sorted(vr.items(), key=lambda kv: -kv[1])
    print("="*100); print(name)
    print(" hand_id %s  hero %s  board %s  pos %s  n_opp %s  players alive %d" % (r["hand_id"], r["hole"], r["board"], r["position"], r["n_opp"], sum(1 for p in r["players"] if not p[2])))
    print(" pot %d owed %d (bet/pot_before %.2f) stack %d risk_pct %.3f spr %.1f" % (r["pot"], r["owed"], r["bet_frac"], r["stack"], r["risk_pct"], r["spr"]))
    print(" bettor seat %s (%s) actual hand %s class %s; hero class %s; base_src %s agg_pos %s tier %s pf_raises %s texture %s" % (r["agg_seat"], r["bettor_id"], r["bettor_hand"], r["bettor_class"], r["hero_class"], r["info"].get("base_src"), r["info"].get("agg_pos"), r["info"].get("strength"), r["info"].get("pf_raises"), r["info"].get("texture")))
    print(" base range: %d hand classes; v_range after narrowing: %d classes: %s" % (len(r["base_range"]), len(vr), ", ".join("%s:%.2g" % kv for kv in top[:14])))
    print(" assumed class mix %s" % {k: round(v, 2) for k, v in ad.items() if v})
    print(" est eq %.3f (n_sims %d, source %s) | re-estimate 4000 sims %.3f | vs un-narrowed base %.3f | TRUE vs bettor hand %.3f | true vs all live %.3f" % (r["eq"], r["n_sims"], r["eq_source"], r["eq_vr"], r["eq_N0"], r["eq_bettor"], r["eq_all"]))
    print(" pot_odds %.4f + buffer .1015 + variance %.5f + cold %.4f = required %.4f; raise thr .7687; commit_factor %.4f; call_thresh(not reachable) %.4f; branch %s" % (r["pot_odds"], r["variance_term"], r["cold_caution"], r["required_eq"], r["commitment_factor"], r["call_thresh"], r["branch"]))
