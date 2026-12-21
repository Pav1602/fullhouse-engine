"""Self-contained copies of the validate ghosts for container mode (only the bot directory is mounted at /bot, but a ghost reads s9/, ghost_bot.py and its profile
from outside it).  From season2-handoff/:  .venv/bin/python -m tools.gate1.make_ghost_sbx
Writes results/gate1/ghost_sbx/<g_xxxxxxxx>/{bot.py, pool/virtual/ghosts/ghost_bot.py, pool/virtual/ghosts/profiles/<id>.json + field.json, s9/}: byte copies of
the repo files (sha256 of each copied file is checked against the original); only bot.py differs (its search path points inside its own directory).
The directory names equal the originals, so bot ids, shim seeds and ghost RNG seeds (profile id) are identical."""
import json, hashlib, os, shutil, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
DEST = S2 / "results" / "experiments" / "realcode" / "ghosts_selfcontained"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
d = json.load(open(S2 / "pool/scenarios/ghost_v0.json"))
names = sorted({Path(p).name for s in d["scenarios"] for k, l in s["lineups"].items() if int(k) <= 10 for p in l})   # seeds 1-10 of the four develop_ghost_* scenarios
idx = {Path(r["dir"]).name: r["bot_id"] for r in json.load(open(S2 / "pool/virtual/ghosts/profiles/index.json"))}
G = S2 / "pool/virtual/ghosts"
n = 0
for nm in names:
    bid = idx[nm]
    t = DEST / nm
    assert not t.exists(), t      # never delete: run once
    gg = t / "pool/virtual/ghosts"
    (gg / "profiles").mkdir(parents=True)
    shutil.copy2(G / "ghost_bot.py", gg / "ghost_bot.py")
    shutil.copy2(G / "profiles" / (bid + ".json"), gg / "profiles" / (bid + ".json"))
    shutil.copy2(G / "profiles" / "field.json", gg / "profiles" / "field.json")
    shutil.copytree(S2 / "s9", t / "s9", ignore=shutil.ignore_patterns("__pycache__"))
    (t / "bot.py").write_text('"""Self-contained copy of the ghost of %s (container mode)."""\nimport os, sys\n_G = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pool", "virtual", "ghosts")\n'
                              '_R = os.path.dirname(os.path.abspath(__file__))\nif _R not in sys.path:\n    sys.path.insert(0, _R)\nif _G not in sys.path:\n    sys.path.insert(0, _G)\n'
                              'from ghost_bot import make_decide\n_decide = make_decide(os.path.join(_G, "profiles", "%s.json"))\n\n\ndef decide(game_state):\n    return _decide(game_state)\n' % (bid, bid))
    for a, b in ((G / "ghost_bot.py", gg / "ghost_bot.py"), (G / "profiles" / (bid + ".json"), gg / "profiles" / (bid + ".json"))):
        assert sha(a) == sha(b)
    for f in (S2 / "s9").rglob("*"):
        if f.is_file() and "__pycache__" not in f.parts:
            assert sha(f) == sha(t / "s9" / f.relative_to(S2 / "s9")), f
    n += 1
print("ghost copies", n, "in", DEST)
