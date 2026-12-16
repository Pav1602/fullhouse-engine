#!/bin/bash
cd "$(dirname "$0")/../.."
R="env PYTHONPATH=. .venv/bin/python -m tools.gate1.run_sealed"
$R --arm skb8 --unseal "Gate 1 sealed look, one run, plan in EXPERIMENTS.md"
$R --arm ev2g --unseal "Gate 1 sealed look, one run, plan in EXPERIMENTS.md"
echo CHAIN_SEALED_DONE
