"""Create experiments/flopfold/{ctrl_logging,base,callflop} bot dirs from bot_src.py. config.json beside each bot:
{"variant": "base"|"callflop", "log_dir": <dir or null>}. Usage: build.py <log_dir>"""
import json, shutil, sys
from pathlib import Path
here = Path(__file__).resolve().parent
log_dir = sys.argv[1] if len(sys.argv) > 1 else None
for name, variant in (("base", "base"), ("callflop", "callflop"), ("nonarrow", "nonarrow")):
    d = here / name
    d.mkdir(exist_ok=True)
    shutil.copy(here / "bot_src.py", d / "bot.py")
    (d / "config.json").write_text(json.dumps({"variant": variant, "log_dir": log_dir if name == "base" else (log_dir + "_" + name if log_dir else None)}))
