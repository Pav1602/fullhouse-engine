"""One machine-wide cap on live bench matches: a pool of N file locks.

On by default with N=20 (BENCH_SLOTS=<N> to change it, BENCH_SLOTS=0 for off). When on, bench.runner.run_one holds one slot for the life of a match
(from before the worker starts until it has been reaped; docker-pool matches hold one around the pool worker's run), so several runs, each launched with many workers, share the machine:
no more than N matches are alive at once across all of them.

Mechanism: N lock files results/.slots/slot_0 ... slot_<N-1>, fcntl.flock(LOCK_EX | LOCK_NB). A holder that dies (even kill -9)
frees its slot, because the kernel drops the lock with the file. Not fair (waiters poll with a short random sleep), which is fine
for a cap. The lock files are opened close-on-exec, so the worker and bot processes do not inherit them.

Runs launched with different N share the same files: a run with N=8 and another with N=4 can together keep 8 alive (both
count from slot_0), but two runs that both say 8 keep to 8. Use the same N everywhere.
"""
import contextlib
import fcntl
import os
import random
import time
from pathlib import Path

from . import S2_ROOT

SLOT_DIR = S2_ROOT / "results" / ".slots"


DEFAULT_SLOTS = 20


def n_slots():
    """BENCH_SLOTS unset (or empty) = DEFAULT_SLOTS; "0" = off."""
    v = os.environ.get("BENCH_SLOTS", "")
    if v.strip() == "":
        return DEFAULT_SLOTS
    try:
        return max(0, int(v))
    except ValueError:
        return DEFAULT_SLOTS


def acquire(n, poll_s=0.15, slot_dir=None):
    """Block until one of the n slot files can be locked; returns the open file object (close it to release)."""
    d = Path(slot_dir) if slot_dir else SLOT_DIR
    d.mkdir(parents=True, exist_ok=True)
    rng = random.Random(os.getpid() ^ time.time_ns())
    order = list(range(n))
    while True:
        rng.shuffle(order)
        for i in order:
            f = open(d / ("slot_%d" % i), "a+")
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return f
            except OSError:
                f.close()
        time.sleep(poll_s * (0.5 + rng.random()))


@contextlib.contextmanager
def hold(n=None, slot_dir=None):
    """`with hold():` is a no-op when BENCH_SLOTS is unset (or n is 0)."""
    n = n_slots() if n is None else n
    if n <= 0:
        yield None
        return
    f = acquire(n, slot_dir=slot_dir)
    try:
        yield f
    finally:
        f.close()
