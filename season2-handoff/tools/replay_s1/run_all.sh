#!/bin/bash
# Regenerates every number in docs/season2/notes/replay-test-opponent-model.md
# Run from season2-handoff/.  Outputs go to $OUT (default: a temp dir).
set -e
cd "$(dirname "$0")/../.."
PY=.venv/bin/python   # no -I on purpose: PYTHONHASHSEED must be honoured; scripts and inputs are our own
T=tools/replay_s1
OUT=${OUT:-/tmp/replay_s1_out}; mkdir -p $OUT
# 0. bot version used (last commit touching the file before the 2026-06-02 matches)
git -C .. log --format='%h %ci %s' -3 -- bots/skantbot8/bot.py
git -C .. show 03c3db6:bots/skantbot8/bot.py | cmp - $T/bot_03c3db6.py && echo "bot file == 03c3db6"
# 1. state-reconstruction validation against the files (pot, winners, stack chain, seats, blinds)
$PY $T/recon.py > $OUT/recon.txt; tail -1 $OUT/recon.txt
# 2. main replay (A and B in one pass). PYTHONHASHSEED=0 twice -> determinism check; seeds 1-4 -> B's hash-order sensitivity
export PYTHONHASHSEED=0
$PY $T/replay.py --bot $T/bot_03c3db6.py --out $OUT/main1.json --rng-probe
$PY $T/replay.py --bot $T/bot_03c3db6.py --out $OUT/main2.json --rng-probe
python3 - <<P
import json
a,b=[json.load(open("$OUT/main%d.json"%i)) for i in (1,2)]
strip=lambda js:[{k:v for k,v in d.items() if k not in("tA","tB")} for d in js["decisions"]]
print("determinism (PYTHONHASHSEED=0, two runs): identical decisions:", strip(a)==strip(b), len(a["decisions"]))
P
python3 $T/analyze.py $OUT/main1.json --list-diff > $OUT/main_analysis.txt; head -34 $OUT/main_analysis.txt
for S in 1 2 3 4 5; do
  PYTHONHASHSEED=$S $PY $T/replay.py --bot $T/bot_03c3db6.py --out $OUT/seed$S.json >/dev/null
done
python3 - <<P
import json
for S in (0,1,2,3,4,5):
    f="$OUT/main1.json" if S==0 else "$OUT/seed%d.json"%S
    D=[d for d in json.load(open(f))["decisions"] if d["known"]]
    print("PYTHONHASHSEED=%d: n=%d  A exact %d  B exact %d  A!=B %d  (A matches real in all A!=B: %s)"%(S,len(D),
        sum(d["A"]==d["real"] for d in D),sum(d["B"]==d["real"] for d in D),sum(d["A"]!=d["B"] for d in D),
        all(d["A"]==d["real"] for d in D if d["A"]!=d["B"])))
P
# 3. control: wrong hand_id formats (rng seeds) should break rng-sensitive decisions
for F in H2 H3 H4; do
  $PY $T/replay.py --bot $T/bot_03c3db6.py --out $OUT/hid_$F.json --hand-id-fmt $F >/dev/null
  echo "hand-id format $F:"; python3 $T/analyze.py $OUT/hid_$F.json | sed -n 1,3p
done
# 4. calling the bot on unknown-card hands too (placeholder cards) must not change known-card results
$PY $T/replay.py --bot $T/bot_03c3db6.py --out $OUT/callunk.json --call-unknown >/dev/null
python3 - <<P
import json
a=json.load(open("$OUT/main1.json"))["decisions"]; b=[d for d in json.load(open("$OUT/callunk.json"))["decisions"] if d["known"]]
k=lambda d:(d["match"],d["hand"],d["street"],d["bot"],d["owed"],d["pot"])
print("call-unknown control: known decisions identical A and B:", [(k(x),x["A"],x["B"]) for x in a]==[(k(x),x["A"],x["B"]) for x in b], len(b))
P
