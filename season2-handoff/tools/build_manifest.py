"""Copy the real season 1 match files into data/real_s1/matches and write MANIFEST.csv.
Originals are only read. Files with no hands (failed/empty matches) are skipped.
Run: python3 -I tools/build_manifest.py"""
import csv, datetime, glob, hashlib, json, os, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = "/home/gsgill/Projects/Poker-bot/fullhouse-engine/q1 results"
DST = os.path.join(ROOT, "data", "real_s1", "matches")
os.makedirs(DST, exist_ok=True)
files = []
for sub in ("iveybot", "skantbot8/skantbot8", "recent_matches"):
    files += sorted(glob.glob(os.path.join(SRC, sub, "*.json")))
rows, first_by_mid = [], {}
for p in files:
    with open(p, "rb") as fh:
        raw = fh.read()
    d = json.loads(raw)
    if not d.get("hands"):
        continue
    sha = hashlib.sha256(raw).hexdigest()
    if sha in {r["sha256"] for r in rows}:
        continue
    new = f"m{len(rows)+1:02d}_{d['match_id'][:8]}.json"
    shutil.copyfile(p, os.path.join(DST, new))
    dup = first_by_mid.get(d["match_id"], "")
    first_by_mid.setdefault(d["match_id"], new)
    rows.append(dict(new_name=new, original_path=p, sha256=sha, match_id=d["match_id"], tournament=d["tournament"],
                     n_hands=len(d["hands"]), file_mtime=datetime.datetime.fromtimestamp(os.path.getmtime(p)).isoformat(timespec="seconds"),
                     dup_of=dup))
with open(os.path.join(ROOT, "data", "real_s1", "MANIFEST.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)
print(len(rows), "files,", len({r['match_id'] for r in rows}), "distinct match_ids,", sum(r['n_hands'] for r in rows), "hands in files")
