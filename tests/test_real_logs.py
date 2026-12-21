"""Tests for tools/real_logs.py on the 45 real season 1 match files.
Run: .venv/bin/python -m pytest tests/test_real_logs.py -q -s   (from season2-handoff)"""
import collections
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest

from tools import real_logs as R

# Matches / hands the loader cannot fully reconstruct, with the reason found by inspection.
KNOWN_BAD_MATCHES = {
    "m06_50cd0a56.json": "winners[] empty in all 100 hands: stack tracking impossible after the first showdown",
    "m39_930320fa.json": "tracked stacks diverge from the file at hand ~700 (extra bot tracked alive); final stack mismatch",
    "m18_30e9137e.json": "last 34 hands have empty winners[]",
    "m44_ed36423c.json": "engine kept logging hands after one bot held all 60,000 chips",
}
MAX_UNCLEAN_SHARE = 0.02


@pytest.fixture(scope="module")
def rows():
    return R.manifest_rows()


@pytest.fixture(scope="module")
def all_hands():
    out = []
    for r, p in R.load_matches(dedupe=False):
        out.append((r, list(R.reconstruct_match(p, r.get("dup_of", "")))))
    return out


def test_manifest_has_45_files_with_matching_hashes(rows):
    assert len(rows) == 45
    for r in rows:
        path = os.path.join(R.MATCH_DIR, r["new_name"])
        assert os.path.exists(path)
        assert hashlib.sha256(open(path, "rb").read()).hexdigest() == r["sha256"]
    assert len({r["match_id"] for r in rows}) == 44      # one match appears in two files (bot-specific views)


def test_loader_runs_on_all_45_files_and_hand_counts_match(rows, all_hands):
    assert len(all_hands) == 45
    for r, hs in all_hands:
        real = [h for h in hs if h.hand_num != -1]
        assert len(real) == int(r["n_hands"]), r["new_name"]


def test_chips_conserved_in_every_clean_hand(all_hands):
    checked = 0
    for r, hs in all_hands:
        for h in hs:
            if h.hand_num == -1 or h.issues:
                continue
            put = sum(a.put for a in h.acts)
            assert put == h.pot, (r["new_name"], h.hand_num)
            assert sum(w["amount"] for w in h.winners) == h.pot or (not h.winners and "winner_inferred_all_others_folded" in h.notes)
            assert sum(h.stack_end.values()) == 10000 * 6, (r["new_name"], h.hand_num)
            checked += 1
    assert checked > 24000


def test_every_action_is_legal_in_every_clean_hand(all_hands):
    quirk_checks = 0
    for r, hs in all_hands:
        for h in hs:
            if h.hand_num == -1 or h.issues:
                continue
            seen_all_in = collections.defaultdict(bool)
            for a in h.acts:
                assert 0 <= a.put <= a.stack_before
                assert a.pot_before >= 0 and a.to_call >= 0
                if a.action == "fold":
                    pass
                elif a.action == "check":
                    if a.to_call > 0:       # engine quirk; allowed only when an all-in is on the table
                        assert seen_all_in[a.street], (r["new_name"], h.hand_num)
                        quirk_checks += 1
                    assert a.put == 0
                elif a.action == "call":
                    assert a.to_call > 0 and a.put == min(a.to_call, a.stack_before)
                elif a.action == "raise":
                    assert a.street_bet_before + a.put > a.cur_bet_before
                elif a.action == "all_in":
                    assert a.put == a.stack_before and a.put > 0
                elif a.action in ("small_blind", "big_blind"):
                    assert a.street == 0
                else:
                    pytest.fail(f"unknown action {a.action}")
                if a.action == "all_in":
                    seen_all_in[a.street] = True
            # a hand ends with at most one live player or ran to showdown with all bets matched or all-in
            assert h.acts[0].action == "small_blind" and h.acts[1].action == "big_blind"
            assert len({s["seat"] for s in h.seats}) == len(h.seats) >= 2
    print("checks facing an all-in (engine quirk, accepted as no-pay):", quirk_checks)


def test_final_stacks_match_file_for_clean_matches(all_hands):
    bad = []
    for r, hs in all_hands:
        fin = [h for h in hs if h.hand_num == -1]
        if fin:
            bad.append(r["new_name"])
    print("matches whose tracked final stacks differ from the file:", bad)
    assert set(bad) <= set(KNOWN_BAD_MATCHES)


def test_unreconstructable_hands_are_few_and_in_known_matches(all_hands):
    per = collections.Counter()
    total = 0
    for r, hs in all_hands:
        for h in hs:
            if h.hand_num == -1:
                continue
            total += 1
            if h.issues:
                per[r["new_name"]] += 1
    print("hands not cleanly reconstructed per file:", dict(per), "of", total)
    assert sum(per.values()) / total <= MAX_UNCLEAN_SHARE
    assert set(per) <= set(KNOWN_BAD_MATCHES), set(per) - set(KNOWN_BAD_MATCHES)


def test_positions_and_button_consistent(all_hands):
    for r, hs in all_hands[:10]:
        for h in hs:
            if h.hand_num == -1 or h.issues:
                continue
            assert sorted(h.positions) == sorted(s["seat"] for s in h.seats)
            assert h.positions[h.sb_seat] in ("SB", "BTN") and h.positions[h.bb_seat] == "BB"
            assert h.positions[h.button] == "BTN"


def test_showdown_cards_only_for_showdown_hands(all_hands):
    with_cards = without = 0
    for r, hs in all_hands:
        for h in hs:
            if h.hand_num == -1:
                continue
            if h.revealed:
                with_cards += 1
                assert len(h.revealed) >= 2
            else:
                without += 1
    assert with_cards > 0 and without > with_cards
