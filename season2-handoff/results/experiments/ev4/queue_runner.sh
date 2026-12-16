#!/bin/bash
# Runs the lines of results/experiments/ev4/queue.txt one at a time (one run_arm4.py at a time; its matches in parallel = results/experiments/ev4/workers.txt, 1 to 3, no load gate).
# A line is a full command; the first line is removed when it starts and kept in queue.current while it runs (put it back on top of queue.txt if the runner is stopped mid-arm: arms resume).
# Stops when queue.txt is empty and queue.stop exists. From season2-handoff/.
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
  echo "$line" > results/experiments/ev4/queue.current
  echo "$(date +%T) START $line" >> results/experiments/ev4/queue.log
  bash -c "$line" >> results/experiments/ev4/queue.log 2>&1
  echo "$(date +%T) END" >> results/experiments/ev4/queue.log
  rm -f results/experiments/ev4/queue.current
done
echo QUEUE_DONE >> results/experiments/ev4/queue.log
