"""Per-decision wall-clock budget.

The real limit is 2 s per decision on half a CPU core, and a timed-out decide()
thread is never killed (so one overrun cascades). We plan for a ceiling well under
1 s. Python cannot preempt a running computation from inside a worker thread, so
every long computation must be an anytime loop that polls `expired()`.
"""
import time

DEFAULT_CEILING_S = 0.75


class Budget:
    def __init__(self, limit_s=DEFAULT_CEILING_S, clock=time.perf_counter):
        self._clock = clock
        self.limit_s = float(limit_s)
        self._t0 = clock()

    def elapsed(self):
        return self._clock() - self._t0

    def remaining(self):
        return self.limit_s - self.elapsed()

    def expired(self):
        return self.elapsed() >= self.limit_s


_CURRENT = Budget(DEFAULT_CEILING_S)


def budget_begin(limit_s=DEFAULT_CEILING_S):
    """Start the budget for the decision about to be made; returns it."""
    global _CURRENT
    _CURRENT = Budget(limit_s)
    return _CURRENT


def budget_current():
    return _CURRENT


def remaining():
    return _CURRENT.remaining()


def expired():
    return _CURRENT.expired()
