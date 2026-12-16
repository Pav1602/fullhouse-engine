"""Feature equality: the cell the bot computed at each trigger (debug counters eqc.cellf / eqc.cellb = index + 1) against the cell
extract.py computes offline from the engine's events for the same decision. Also checks the trigger itself.
  cellcheck.py RUN_DIR"""
import glob, gzip, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import extract as X
tot = same_f = same_b = nf = nb = trig_bot = trig_both = trig_off_only = 0
bad = []
for p in sorted(glob.glob(sys.argv[1] + "/*.json.gz")):
    rec = json.load(gzip.open(p, "rt"))
    dec = {(h["hid"], d["k"]): d for h in rec["hands"] for d in h["dec"]}
    rows = {}
    for h in rec["hands"]:
        for r in X.hand_rows(rec, h, "rec", "x") if False else []:
            pass
    _, rs = X.one((p, "rec"))
    rows = {(r["hand"], r["k"]): r for r in rs}
    for key, d in dec.items():
        dbg = d.get("dbg") or {}
        t = dbg.get("eqc.trig", 0) > 0
        r = rows.get(key)
        if t:
            trig_bot += 1
            if r is None or not r["trig"]:
                bad.append(("trig_bot_only", key, d.get("act"))); continue
            trig_both += 1
            if "eqc.cellf" in dbg:
                nf += 1; same_f += (dbg["eqc.cellf"] - 1 == r["cell_face"])
                if dbg["eqc.cellf"] - 1 != r["cell_face"]: bad.append(("face", key, dbg["eqc.cellf"] - 1, r["cell_face"]))
            if "eqc.cellb" in dbg:
                nb += 1; same_b += (dbg["eqc.cellb"] - 1 == r["cell_bet"])
                if dbg["eqc.cellb"] - 1 != r["cell_bet"]: bad.append(("bet", key, dbg["eqc.cellb"] - 1, r["cell_bet"]))
        elif r is not None and r["trig"] and not dbg.get("eqc.view_bad"):
            # offline trigger without a bot trigger: only possible if the reply was changed (offline sees the final action)
            trig_off_only += 1
print({"bot_triggers": trig_bot, "matched_offline_trigger": trig_both, "face_cells_equal": "%d/%d" % (same_f, nf), "bet_cells_equal": "%d/%d" % (same_b, nb), "offline_only": trig_off_only})
print(bad[:15])
