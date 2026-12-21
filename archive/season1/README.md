# Season 1 working scripts (archive)

One-off scripts, logs and result files from developing the season 1 bot (skantbot 7.x to 8), moved here out of the
repository root so the root shows only the living parts. Nothing here is imported by the engine, sandbox, harness, bots,
demo or tests. The notes that go with them are in `docs/season1/`.

The `_paper_*`, `_trace_*` and `_verify_*` scripts and the notes `TRACE_2A_v77.md`, `BUST_LOG_HAND_INDEX.md` hold the
hand-by-hand method (paper hands, trace tables) the first bot was built with.

How to run one: change to the repository root and put the root on the module path.

    cd <repository root>
    PYTHONPATH=. .venv/bin/python archive/season1/scripts/_paper_hands.py

Paths: the scripts find the root through `__file__` (fixed on the move) and read their input files from this folder
(fixed on the move). Scripts that write a log under a bare name (for example `stage2_log.txt`) write it into the current
directory, which is the repository root; move it into this folder afterwards. Shell scripts here (`run_*.sh`) expect the
root as current directory and a `.venv` there. Many scripts need `harness/`, `bots/skantbot*/` and `harness/results/` as
they were; they are a record of how the bot was built, not a maintained tool.
