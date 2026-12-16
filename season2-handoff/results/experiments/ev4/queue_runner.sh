#!/bin/bash
# Runs the lines of results/experiments/ev4/queue.txt one at a time (one run_arm4.py at a time = at most 4 matches in parallel; each chunk waits for load < 24).
# A line is a full command; the first line is removed when it starts. Stops when queue.txt is empty and queue.stop exists. From season2-handoff/.
cd "$(dirname "$0")/../../.."
Q=results/experiments/ev4/queue.txt
touch $Q
while true; do
  line=$(head -n1 $Q)
  if [ -z "$line" ]; then
    [ -f results/experiments/ev4/queue.stop ] && break
    sleep 20; continue
  fi
  sed -i '1d' $Q
  echo "$(date +%T) START $line" >> results/experiments/ev4/queue.log
  bash -c "$line" >> results/experiments/ev4/queue.log 2>&1
  echo "$(date +%T) END" >> results/experiments/ev4/queue.log
done
echo QUEUE_DONE >> results/experiments/ev4/queue.log
