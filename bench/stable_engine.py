"""EXPLORATION ONLY: NOT THE OFFICIAL DEALING.

Seat-stable decks. The official engine deals hole cards to the players still alive
(seat i of the alive list gets deck[2i:2i+2]) and then the board from deck[2n:2n+5],
n = number alive. Two paired matches that differ in who has busted therefore see
different boards and hole cards. Here each ORIGINAL seat (index in the full bot list
of the match) always gets deck[2k:2k+2], and the board always comes from
deck[2N:2N+5], N = number of original seats, whoever is alive.

With nobody busted this is identical to the official dealing (n == N). Everything else
in the engine is untouched: only `_deal_hole_cards` is overridden (plus the deck index
it leaves behind, so the board is drawn from the fixed positions). It works on the 2026
and the 2027 engine (the deck code is the same in both).

Installed by patching the name `PokerEngine` inside the driver's `sandbox.match`
module (no vendored file is edited): see `install`.
"""


def make_stable_engine_class(base, all_ids):
    all_ids = list(all_ids)
    slot = {bid: i for i, bid in enumerate(all_ids)}

    class StableDeckEngine(base):
        _stable_all_ids = all_ids

        def _deal_hole_cards(self):
            # all_ids empty (engine unit tests, no match context): original seat == current seat, N == n,
            # which is exactly the official dealing.
            n_all = len(all_ids) or len(self.players)
            for p in self.players:
                k = slot.get(p.bot_id, p.seat) if all_ids else p.seat
                p.hole_cards = list(self._deck_cards[2 * k: 2 * k + 2])
            self._deck_idx = 2 * n_all      # board = deck[2N : 2N+5]

    StableDeckEngine.__name__ = "StableDeckEngine"
    return StableDeckEngine


def install(match_module, all_ids):
    """Replace match_module.PokerEngine by the seat-stable subclass. Returns the original."""
    orig = match_module.PokerEngine
    match_module.PokerEngine = make_stable_engine_class(orig, all_ids)
    return orig
