"""Recording wrapper: loads the frozen ev2g bot unchanged, appends every action_request it receives (and nothing else) to
corpus/<pid>.jsonl as {"m": match id, "state": request}. Used once to build corpus_2027.jsonl.gz for tests/test_can_raise_guard.py."""
import importlib.util, json, os
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_HERE))
_spec = importlib.util.spec_from_file_location("real_bot_rec", os.path.join(_ROOT, "frozen", "ev2g", "bot.py"))
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
_F = open(os.path.join(_ROOT, "corpus", "%d.jsonl" % os.getpid()), "a")


def decide(state):
    if isinstance(state, dict) and state.get("type") == "action_request":
        hid = str(state.get("hand_id"))
        _F.write(json.dumps({"m": hid.rsplit("_h", 1)[0], "state": state}) + "\n")
        _F.flush()
    return _mod.decide(state)
