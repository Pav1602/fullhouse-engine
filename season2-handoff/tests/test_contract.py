"""Contract tests: a bot may depend only on what the real sandbox sends.

See bench/contract/contract.py and docs/season2/notes/message-schema.md.
"""
import json
import sys
import textwrap
from pathlib import Path

import pytest

S2 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(S2))
from bench.contract import contract as C  # noqa: E402

REFS = ["template", "aggressor", "mathematician", "ref_bot_2", "shark"]


def bot(name):
    return S2 / "bots" / name / "bot.py"


def write_bot(tmp_path, src):
    p = tmp_path / "bot.py"
    p.write_text(textwrap.dedent(src))
    return p


# ---- schema ---------------------------------------------------------------

def test_schema_covers_only_the_two_real_message_types_and_enough_hands():
    s = C.load_schema()
    assert set(s["message_types"]) == {"action_request", "warmup"}
    assert s["source"]["total_hands"] >= 2000
    assert len(s["message_types"]["action_request"]["keys"]) >= 30
    ar = s["message_types"]["action_request"]["keys"]
    assert "match_action_log[].amount" in ar and ar["match_action_log[].amount"]["ever_null"]
    assert ar["players[].hole_cards"]["types"] == ["null"]
    assert "hand_complete" not in json.dumps(s["message_types"])


# ---- reference bots pass ---------------------------------------------------

@pytest.mark.parametrize("name", REFS)
def test_reference_bots_pass(name):
    r = C.check_bot(bot(name))
    assert r["static"]["ok"], r["static"]["findings"]
    assert r["dynamic"]["ok"], r["dynamic"]["findings"]
    assert r["validator"]["passed"], r["validator"]
    assert r["ok"]


# ---- skantbot8 must fail, naming hand_complete and the line ----------------

def test_skantbot8_fails_naming_hand_complete_and_line():
    r = C.check_bot(bot("skantbot8"))
    assert not r["ok"]
    hits = [f for f in r["static"]["findings"] if f["kind"] == "message_type_not_sent"]
    assert hits, r["static"]["findings"]
    assert hits[0]["line"] == 706
    assert "hand_complete" in hits[0]["message"]
    # keys that exist only in hand_complete are flagged too
    keys = {f["message"].split("'")[1] for f in r["static"]["findings"] if f["kind"] == "key_not_in_schema"}
    assert {"events", "final_stacks"} <= keys
    # dynamic: reads hand_complete-only keys and its decisions change when hand_complete is delivered
    kinds = {f["kind"] for f in r["dynamic"]["findings"]}
    assert "reads_non_contract_message" in kinds
    assert "decisions_depend_on_non_contract_messages" in kinds
    # the official validator alone does not catch this
    assert r["validator"]["passed"]


# ---- the check itself must catch each class of mistake ---------------------

def test_catches_message_type_via_alias(tmp_path):
    p = write_bot(tmp_path, '''
        def decide(s):
            t = s.get("type")
            if t == "hand_complete":
                return {"action": "fold"}
            return {"action": "check"} if s["can_check"] else {"action": "fold"}
    ''')
    f = C.check_bot_static(p)
    assert not f["ok"]
    assert any(x["kind"] == "message_type_not_sent" and x["line"] == 4 for x in f["findings"])


def test_catches_unknown_key_in_nested_structure_and_helper(tmp_path):
    p = write_bot(tmp_path, '''
        def helper(pl):
            return pl["hole_cards_revealed"]
        def decide(s):
            for p in s["players"]:
                helper(p)
            return {"action": "fold"}
    ''')
    f = C.check_bot_static(p)
    assert any(x["kind"] == "key_not_in_schema" and "players[].hole_cards_revealed" in x["message"] and x["line"] == 3
               for x in f["findings"])


def test_catches_output_and_file_writes_and_banned(tmp_path):
    p = write_bot(tmp_path, '''
        import sys, threading
        def decide(s):
            print("hi")
            sys.stderr.write("x")
            open("/tmp/x", "w").write("1")
            return {"action": "fold"}
    ''')
    kinds = {x["kind"] for x in C.check_bot_static(p)["findings"]}
    assert {"stdout_write", "stderr_write", "file_write", "forbidden_import"} <= kinds


def test_dynamic_catches_runtime_key_and_hidden_dependency(tmp_path):
    # key name built at runtime: static cannot see it, dynamic does
    p = write_bot(tmp_path, '''
        def decide(s):
            k = "your_" + "secret"
            s.get(k)
            return {"action": "check"} if s["can_check"] else {"action": "fold"}
    ''')
    d = C.check_bot_dynamic(p, hands=10)
    assert any(x["kind"] == "key_not_in_schema" and "your_secret" in x["message"] for x in d["findings"])
    # state that only changes when a stray message arrives
    p2 = write_bot(tmp_path, '''
        SEEN = [0]
        def decide(s):
            if s.get("type") not in ("action_request", "warmup"):
                SEEN[0] += 1
                return {}
            if s.get("type") == "warmup":
                return {"ok": True}
            return {"action": "fold"} if SEEN[0] else ({"action": "check"} if s["can_check"] else {"action": "call"})
    ''')
    d2 = C.check_bot_dynamic(p2, hands=20)
    assert any(x["kind"] == "decisions_depend_on_non_contract_messages" for x in d2["findings"])


def test_clean_bot_passes(tmp_path):
    p = write_bot(tmp_path, '''
        def decide(s):
            if s.get("type") != "action_request":
                return {"ok": True}
            return {"action": "check"} if s["can_check"] else {"action": "fold"}
    ''')
    r = C.check_bot(p)
    assert r["ok"], r


# ---- recorder bot -----------------------------------------------------------

def test_recorder_is_legal_and_validator_clean():
    rec = S2 / "bench/contract/recorder_bot/bot.py"
    assert C.run_validator(rec)["passed"]      # validator has no file-write rule: it would not catch this bot
    assert not C.check_bot_static(rec)["ok"]   # our static check does (local-only bot, never submitted)
    assert C.check_bot_dynamic(rec, hands=10)["ok"]  # no record_path.txt, so it writes nothing


# ---- both engines (2026 a80b269 and 2027 branch) ------------------------------

def test_2027_schema_has_exactly_the_documented_new_keys():
    s27 = C.load_schema("2027")
    assert set(s27["message_types"]) == {"action_request", "warmup"}
    assert s27["source"]["total_hands"] >= 2000
    assert C.only_2027_paths() == {"small_blind", "big_blind", "can_raise"}
    ar = s27["message_types"]["action_request"]["keys"]
    assert not ar["match_action_log[].amount"]["ever_null"]      # 2026: null for call/check/fold/all_in


def test_2027_only_key_by_subscript_is_rejected_static_and_dynamic(tmp_path):
    p = write_bot(tmp_path, '''
        def decide(s):
            if s.get("type") != "action_request":
                return {"ok": True}
            if s["can_raise"] and s["big_blind"] > 0:
                return {"action": "call"}
            return {"action": "check"} if s["can_check"] else {"action": "fold"}
    ''')
    r = C.check_bot(p)
    assert not r["ok"]
    assert any(f["kind"] == "engine_2027_key_without_fallback" for f in r["static"]["findings"])
    assert any(f["kind"] == "engine_2027_key_without_fallback" for f in r["dynamic"]["findings"])
    assert r["dynamic_2027"]["ok"]            # fine on 2027 itself: the failure is the missing fallback on 2026


def test_2027_only_key_with_fallback_is_accepted(tmp_path):
    p = write_bot(tmp_path, '''
        def decide(s):
            if s.get("type") != "action_request":
                return {"ok": True}
            bb = s.get("big_blind", 100)
            if s.get("can_raise", True) and bb > 0 and s["amount_owed"] > 10 * bb:
                return {"action": "fold"}
            return {"action": "check"} if s["can_check"] else {"action": "call"}
    ''')
    r = C.check_bot(p)
    assert r["ok"], r
    assert any(k["path"] == "can_raise" for k in r["dynamic_2027"]["keys_read"])


def test_reference_bots_pass_on_2027_too():
    for n in REFS:
        assert C.check_bot_dynamic(bot(n), engine="2027")["ok"]
