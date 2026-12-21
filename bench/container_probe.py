"""Helpers to drive the official runner inside pool containers for isolation tests (no match.py)."""
import json
import subprocess
import sys

from .pool import ContainerPool, exec_cmd


def run_probe(name, probe, timeout=120, bot_path="/bot/bot.py"):
    """Start `python3 -u /runner.py` in container `name` via exec, send one action_request with the probe, return (reply|None, rc)."""
    env = {"BOT_PATH": bot_path, "BOT_DATA_DIR": "/bot/data", "ACTION_TIMEOUT": "20"}
    p = subprocess.Popen(exec_cmd(name, env), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        p.stdin.write(json.dumps({"type": "action_request", "probe": probe}) + "\n")
        p.stdin.flush()
        line = p.stdout.readline()
        reply = json.loads(line) if line.strip() else None
    except Exception:
        reply = None
    try:
        p.stdin.close()
    except Exception:
        pass
    try:
        rc = p.wait(timeout=120)
    except subprocess.TimeoutExpired:
        p.kill()
        rc = None
    return reply, rc
