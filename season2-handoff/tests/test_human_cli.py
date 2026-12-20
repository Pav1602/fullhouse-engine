"""The old-runner path of bots/human_cli/bot.py: decide() answers an action_request and a hand_complete."""
import importlib.util
import sys
from pathlib import Path

S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2))
SEAT = S2.parent / "bots" / "human_cli" / "bot.py"


def load():
    spec = importlib.util.spec_from_file_location("human_cli_bot", str(SEAT))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def scripted(inputs, lines):
    it = iter(inputs)

    def inp(prompt=""):
        lines.append(prompt)
        try:
            return next(it)
        except StopIteration:
            raise EOFError
    return inp


def test_old_runner_request_and_hand_complete():
    from engine.game import PokerEngine
    bot = load()
    lines = []
    # inputs: bad ones are re-asked, old spellings work, then ENTER after the review
    bot.set_io(scripted(["ch", "r 1", "zzz", "ca", "", ""], lines), lambda t="": lines.append(t))
    eng = PokerEngine("h1", ["human_cli", "villain"], dealer_seat=0, seed=5)
    st = eng.start_hand()                       # heads-up: the dealer (human_cli) is the small blind and acts first
    assert st["seat_to_act"] == 0 and st["amount_owed"] == 50
    assert bot.decide(st) == {"action": "call"}          # 'ch' (cannot check), 'r 1' (too small), 'zzz' re-asked, then 'ca'
    assert sum(1 for x in lines if x.startswith("  ! ")) == 3
    assert any("Your cards" in x for x in lines)
    st = eng.apply_action(0, {"action": "call"})
    st = eng.apply_action(1, {"action": "raise", "amount": 300})
    st = eng.apply_action(0, {"action": "fold"})
    assert st["type"] == "hand_complete"
    st["all_hole_cards"] = {p.bot_id: [str(c) for c in p.hole_cards] for p in eng.players}   # what the season 1 runner adds
    assert bot.decide(st) == {}
    text = "\n".join(lines)
    assert "villain wins" in text and "Cards this hand" in text and "Action log" in text and "Press [ENTER]" in text


def test_old_runner_eof_folds_and_quit_folds_forever():
    from engine.game import PokerEngine
    bot = load()
    bot.set_io(scripted([], []), lambda t="": None)
    st = PokerEngine("h2", ["a", "b"], seed=1).start_hand()
    assert bot.decide(st) == {"action": "fold"}
    bot.set_io(scripted(["q"], []), lambda t="": None)
    assert bot.decide(st) == {"action": "fold"}
    assert bot.decide(st) == {"action": "fold"}          # quit: every later request folds without asking
