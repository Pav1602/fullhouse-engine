#!/bin/bash
# Sandbox-equivalence sample: 12 house + 12 ghost ev2g_debug matches in bench "docker" mode (unnamed --rm containers via the podman shim; no name/label/prune removal), 4 workers.
cd "$(dirname "$0")/../.."
P=.venv/bin/python
while read -r fam only; do
  extra=""; [ "$fam" = ghost ] && extra="--ghost-root results/gate1/ghost_sbx"
  $P -m tools.gate1.run_gate1 --family $fam --arm ev2g --seeds 201-212 --mode docker --workers 4 --only "$only" $extra
done < results/gate1/sbx_only.txt
echo CHAIN_SBX_DONE
