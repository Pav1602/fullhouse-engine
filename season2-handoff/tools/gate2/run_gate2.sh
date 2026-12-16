#!/bin/bash
# Gate 2 runner.  From season2-handoff/:   tools/gate2/run_gate2.sh results/experiments/ev3/frozen/<candidate> [steps] [workers]
#   steps default = g21h,g21g,g21c,g22,g24b,g25,twin  (g22x runs by itself when the fixed rule asks for it).  workers default 6, never above 6.
#   Plumbing check (develop units only, ev3g against itself, 3 matches at once):  tools/gate2/run_gate2.sh results/experiments/ev3/frozen/ev3g g21h,g21g,g21c,g22,g24b,g25 3 plumbing
# Writes results/gate2/<name>/run.log and report.md.  Needs the container shim first on PATH (podman shim, see real-code-bench.md).
cd "$(dirname "$0")/../.." || exit 1
BUILD="$1"; STEPS="${2:-g21h,g21g,g21c,g22,g24b,g25,twin}"; W="${3:-6}"; MODE="${4:-real}"
[ -d "$BUILD" ] || { echo "no such build folder: $BUILD"; exit 1; }
NAME=$(basename "$BUILD")
export PYTHONHASHSEED=0
[ "$MODE" = plumbing ] && export G2_GATE=1000   # plumbing: cap 3 matches and nice 19 instead of the load gate
export PATH="$PWD/pool/qual/bin:$PWD/sandbox_local:$PATH"
OUT="results/gate2/$NAME"; [ "$MODE" = plumbing ] && OUT="results/gate2/plumbing"
mkdir -p "$OUT"
FLAG=""; [ "$MODE" = plumbing ] && FLAG="--plumbing"
nice -n 19 .venv/bin/python -m tools.gate2.run_gate2 "$BUILD" --steps "$STEPS" --workers "$W" $FLAG 2>&1 | tee -a "$OUT/run.log"
if [ "$MODE" = plumbing ]; then .venv/bin/python -m tools.gate2.gate2_report ev3g --plumbing; else .venv/bin/python -m tools.gate2.gate2_report "$NAME"; fi
