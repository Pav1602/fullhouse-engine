# River solver benchmark scripts

Written by a research agent on 15 December 2026 to measure whether a river subgame can be solved live in pure numpy. The timings are in ../river_solver_benchmark.md.

Status: a first measurement on one machine. The solver's own best-response check passes and its terminal values match a brute-force matrix, but nothing here has been cross-checked against an independent solver or reviewed line by line. Treat it as a starting point, not as trusted code.
