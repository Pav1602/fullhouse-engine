"""Reconstruct hole cards and board for any hand from the match seed alone.

Mirrors the official engine exactly (engine/game.py:357-377, sandbox/match.py:249):
  hand_seed = seed * 1000003 + hand_num
  deck      = 52 cards in rank-major order "23456789TJQKA" x "shdc"
  random.Random(hand_seed).shuffle(deck)
  hole cards: seat i (index in the alive list) gets deck[2i:2i+2]
  board: the next 5 cards, no burn cards (flop 3, turn 1, river 1)
Only list positions matter to shuffle(), so plain strings reproduce the engine's
eval7.Card order. Which bot sits in seat i depends on who is alive, so
`reconstruct_match` replays stacks from per-hand net chips.
"""
import random

RANKS = "23456789TJQKA"
SUITS = "shdc"
STARTING_STACK = 10_000


def hand_seed(seed: int, hand_num: int) -> int:
    return seed * 1000003 + hand_num


def shuffled_deck(seed: int, hand_num: int) -> list:
    cards = [r + s for r in RANKS for s in SUITS]
    random.Random(hand_seed(seed, hand_num)).shuffle(cards)
    return cards


def deal(seed: int, hand_num: int, n_players: int = 6) -> dict:
    """{'hole': [[c,c], ...] indexed by seat in the alive list, 'board': [5 cards]}."""
    d = shuffled_deck(seed, hand_num)
    hole = [d[2 * i: 2 * i + 2] for i in range(n_players)]
    k = 2 * n_players
    return {"hole": hole, "board": d[k: k + 5]}


def deal_stable(seed: int, hand_num: int, n_seats: int = 6) -> dict:
    """Seat-stable dealing (bench/stable_engine.py, EXPLORATION ONLY): ORIGINAL seat k always gets deck[2k:2k+2]
    and the board is deck[2N:2N+5], N = number of original seats, whoever is alive."""
    d = shuffled_deck(seed, hand_num)
    return {"hole": [d[2 * i: 2 * i + 2] for i in range(n_seats)], "board": d[2 * n_seats: 2 * n_seats + 5]}


def reconstruct_match(bot_ids: list, per_hand_net: dict, seed: int, n_hands: int, stable: bool = False) -> list:
    """Per hand: alive bots (seat order), dealer seat, hole cards by bot_id, full board.

    per_hand_net[bot_id][h] is that bot's chip change in hand h (0 if not seated).
    A bot is alive in hand h iff its stack before h is > 0 (match.py:244).
    """
    stacks = {b: STARTING_STACK for b in bot_ids}
    out = []
    for h in range(n_hands):
        alive = [b for b in bot_ids if stacks[b] > 0]
        if len(alive) < 2:
            break
        if stable:
            d = deal_stable(seed, h, len(bot_ids))
            hole = {b: d["hole"][bot_ids.index(b)] for b in alive}
        else:
            d = deal(seed, h, len(alive))
            hole = {b: d["hole"][i] for i, b in enumerate(alive)}
        out.append({
            "hand_num": h,
            "alive": alive,
            "dealer_seat": h % len(alive),   # match.py:253 (dealer counter == hand_num)
            "hole": hole,
            "board": d["board"],
        })
        for b in bot_ids:
            stacks[b] += per_hand_net[b][h]
    return out
