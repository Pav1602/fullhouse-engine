"""One validator, two rule sets: default = season 1 rules, --rules official = the vendored organiser validator."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
S2 = ROOT / "season2-handoff"
PY = S2 / ".venv" / "bin" / "python"
BOTS = [ROOT / "bots" / n for n in ("skantbot7.9", "skantbot7.13", "skantbot8", "human_cli")] + \
       [S2 / "results" / "experiments" / "ev3" / "frozen" / n for n in ("ev8u", "ev11")]
# verdicts of the season 1 validator recorded before --rules existed
LEGACY = {"skantbot7.9": True, "skantbot7.13": True, "skantbot8": True, "human_cli": False, "ev8u": True, "ev11": False}


def run(script, bot, *extra):
    r = subprocess.run([str(PY if PY.exists() else sys.executable), str(script), str(bot / "bot.py"), "--json", *extra],
                       capture_output=True, text=True, env={"PYTHONHASHSEED": "0", "PATH": "/usr/bin:/bin"})
    d = json.loads(r.stdout)
    norm = lambda xs: [x.replace("/season2-handoff/", "/") for x in xs]      # tracebacks name the script; the old folder name is now a symlink to the root
    return d["passed"], norm(d["errors"]), norm(d["warnings"])


@pytest.mark.parametrize("bot", BOTS, ids=lambda b: b.name)
def test_default_is_legacy(bot):
    assert run(ROOT / "harness" / "validator_cli.py", bot)[0] == LEGACY[bot.name]


@pytest.mark.parametrize("bot", BOTS, ids=lambda b: b.name)
def test_official_equals_season2_validator(bot):
    assert run(ROOT / "harness" / "validator_cli.py", bot, "--rules", "official") == run(S2 / "sandbox" / "validator.py", bot)
