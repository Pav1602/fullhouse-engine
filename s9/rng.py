"""Deterministic private random stream.

Seed = mix(our hole cards from every hand seen so far, hand id, decision counter),
plain 64-bit integer arithmetic (no hash(), so it is stable across processes).
Opponents never see our hole cards (except at showdown), so they cannot rebuild
the stream; identical private history gives an identical stream, so paired tests
stay exact.
"""
import random

_M = (1 << 64) - 1
_RANKS = "23456789TJQKA"
_SUITS = "shdc"


def _mix64(x):
    """splitmix64 finaliser."""
    x = (x + 0x9E3779B97F4A7C15) & _M
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & _M
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & _M
    return x ^ (x >> 31)


def _fnv64(text):
    h = 0xCBF29CE484222325
    for ch in str(text):
        h = ((h ^ ord(ch)) * 0x100000001B3) & _M
    return h


def _card_index(c):
    try:
        return _RANKS.index(c[0]) * 4 + _SUITS.index(c[1])
    except (ValueError, IndexError, TypeError):
        return 52 + (_fnv64(c) & 0xFF)


class PrivateRng:
    def __init__(self):
        self.acc = 0x5EED5EED5EED5EED     # fixed start; the secret part is the hole-card history
        self.seen = set()
        self.counter = 0
        self.hand_id = ""

    def begin_decision(self, state):
        """Fold this hand's hole cards in (once per hand id) and advance the counter."""
        hid = state.get("hand_id", "")
        if hid not in self.seen:
            self.seen.add(hid)
            cards = sorted(_card_index(c) for c in (state.get("your_cards") or []))
            v = 1
            for c in cards:
                v = v * 131 + c + 1
            self.acc = _mix64(self.acc ^ _mix64(v))
        self.hand_id = hid
        self.counter += 1

    def seed(self):
        return _mix64(self.acc ^ _mix64(_fnv64(self.hand_id)) ^ _mix64(self.counter * 0xD1B54A32D192ED03 & _M))

    def random(self):
        """A fresh random.Random for the current decision (same seed on every call within it)."""
        return random.Random(self.seed())


_STREAM = PrivateRng()


def rng_reset():
    global _STREAM
    _STREAM = PrivateRng()


def rng_begin_decision(state):
    _STREAM.begin_decision(state)


def hidden_acc():
    """The secret part of the private stream (our hole cards from every hand so far, mixed): audit coins are seeded from it (s9/audit.py)."""
    return _STREAM.acc


def decision_seed():
    return _STREAM.seed()


def decision_random():
    return _STREAM.random()
