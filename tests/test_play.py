"""Tests for tools/play.py (the terminal play table). Scripted input, no waiting (--pace 0)."""
import itertools
import json
import sys
from pathlib import Path

S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2))
sys.path.insert(0, str(S2 / "tools"))

import play  # noqa: E402


def scripted(items, repeat_last=False):
    it = iter(items)
    last = [None]

    def fn(prompt=""):
        try:
            last[0] = next(it)
        except StopIteration:
            if repeat_last:
                return last[0]
            raise EOFError
        return last[0]
    return fn


def run(tmp_path, argv, inputs, repeat_last=False):
    lines = []
    rc = play.main(["--pace", "0", "--ascii", "--out-dir", str(tmp_path)] + argv, scripted(inputs, repeat_last),
                   lambda t="": lines.append(t))
    return rc, "\n".join(lines), getattr(play.main, "last_session", None)


def history(tmp_path):
    files = sorted(Path(tmp_path).glob("*.jsonl"))
    assert files, "no history file"
    return files[-1], [json.loads(x) for x in files[-1].read_text().splitlines()]


def test_headsup_five_hands_calls_and_replay(tmp_path):
    rc, text, sess = run(tmp_path, ["--bot", "tight", "--hands", "5", "--seed", "3"], ["c"], repeat_last=True)
    assert rc == 0
    f, recs = history(tmp_path)
    assert len(recs) == 5
    for r in recs:
        assert sum(s["stack_start"] for s in r["seats"]) == 20000
        assert sum(v["net"] for v in r["result"].values()) == 0
        assert sum(v["stack_end"] for v in r["result"].values()) == 20000
    assert sum(sess.stacks.values()) == 20000
    assert "Session summary" in text and str(f) in text
    out = []
    assert play.main(["--replay", str(f), "--hand", "3", "--ascii"], out=lambda t="": out.append(t)) == 0
    assert "Hand 3" in out[0] and any("Result" in x for x in out)


def test_six_player_default_table_human_folds(tmp_path):
    rc, text, sess = run(tmp_path, ["--table", "6max", "--hands", "3", "--seed", "11"], ["f"], repeat_last=True)
    assert rc == 0
    _, recs = history(tmp_path)
    assert len(recs) == 3
    assert [r["dealer_seat"] for r in recs] == [0, 1, 2]
    for r in recs:
        pos = {s["position"]: s["seat"] for s in r["seats"]}
        d = r["dealer_seat"]
        assert pos["BTN"] == d and pos["SB"] == (d + 1) % 6 and pos["BB"] == (d + 2) % 6
        assert [a["action"] for a in r["actions"][:2]] == ["small_blind", "big_blind"]
        assert sum(v["stack_end"] for v in r["result"].values()) == 60000
    assert sum(sess.stacks.values()) == 60000
    assert "seat 3: ev11" in text   # the table says who sits where (the default bot, v1, is the frozen build ev11)


def test_illegal_inputs_are_reasked_and_never_reach_the_engine(tmp_path):
    rc, text, sess = run(tmp_path, ["--bot", "tight", "--hands", "1", "--seed", "3"],
                         ["r 1", "x", "", "r 999999", "r", "r abc", "?", "f"])
    assert rc == 0
    assert text.count("  ! ") == 6
    _, recs = history(tmp_path)
    mine = [a for a in recs[0]["actions"] if a["id"] == "human" and a["action"] not in ("small_blind", "big_blind")]
    assert [a["action"] for a in mine] == ["fold"]
    assert [e["bot_id"] for e in recs[0]["match_log"]].count("human") == 1


def test_path_guard(tmp_path):
    for sub in ("candidates", "src", "forecast", "staged_x", "virtual", "qual"):
        bad = S2 / "pool" / sub / "x" / "bot.py"
        rc, text, _ = run(tmp_path, ["--bot", str(bad), "--i-wrote-this"], [])
        assert rc == 2 and "REFUSED" in text, sub
    rc, text, _ = run(tmp_path, ["--bot", str(S2 / "pool" / "candidates" / "x" / "bot.py")], [])
    assert rc == 2 and "REFUSED" in text
    # a path outside our own folders needs the flag
    mine = tmp_path / "mybot" / "bot.py"
    mine.parent.mkdir()
    mine.write_text("def decide(s):\n    return {'action': 'fold'}\n")
    rc, text, _ = run(tmp_path, ["--bot", str(mine)], [])
    assert rc == 2 and "--i-wrote-this" in text
    rc, text, _ = run(tmp_path, ["--bot", str(mine), "--i-wrote-this", "--hands", "2"], ["c"], repeat_last=True)
    assert rc == 0


def test_same_seed_same_inputs_same_hands(tmp_path):
    outs = []
    for k in range(2):
        d = tmp_path / str(k)
        run(d, ["--bot", "tight", "--hands", "4", "--seed", "7"], ["c", "c", "k", "f", "c", "c", "c", "k"], repeat_last=True)
        _, recs = history(d)
        outs.append([(r["hole_cards"], r["board"], r["actions"], r["result"]) for r in recs])
    assert outs[0] == outs[1] and len(outs[0]) == 4


def test_first_bet_says_bets_raise_says_raises_to_and_minimum_shown(tmp_path):
    # the human bets 300 whenever the table offers a first bet, otherwise calls; the station calls
    lines = []

    def inp(prompt=""):
        recent = [l for l in lines[-12:] if l.startswith("  Smallest legal")]
        return "b 300" if recent and "bet:" in recent[-1] else "c"
    rc = play.main(["--pace", "0", "--ascii", "--out-dir", str(tmp_path), "--bot", "station", "--hands", "6", "--seed", "5"],
                   inp, lambda t="": lines.append(t))
    text = "\n".join(lines)
    assert rc == 0
    assert "Smallest legal bet: 100" in text and "Smallest legal raise: to 200" in text
    assert "  you bet 300" in text and "you raise to 300" not in text.split("--- FLOP")[1].split("Hand over")[0]
    assert "you bet 300" in text          # also in the "This hand" summary lines
    _, recs = history(tmp_path)
    for r in recs:     # the saved record keeps the engine's words
        assert all(a["action"] != "bet" for a in r["actions"])
    out = []
    assert play.main(["--replay", str(history(tmp_path)[0]), "--hand", "1", "--ascii"], out=lambda t="": out.append(t)) == 0


def test_label_bets_unit():
    acts = [{"street": "preflop", "action": "raise"}, {"street": "flop", "action": "raise"}, {"street": "flop", "action": "raise"},
            {"street": "turn", "action": "check"}, {"street": "turn", "action": "raise"}]
    got = [a["action"] for a in play.label_bets(acts)]
    assert got == ["raise", "bet", "raise", "check", "bet"]
    st = dict(street="flop", current_bet=0, min_raise_to=100, your_stack=900, your_bet_this_street=0, can_raise=True)
    assert "Smallest legal bet: 100" in play.min_line(st)
    st2 = dict(st, current_bet=300, min_raise_to=600)
    assert "Smallest legal raise: to 600" in play.min_line(st2)
    assert "Smallest legal raise" in play.min_line(dict(st, street="preflop", current_bet=0, min_raise_to=200))
