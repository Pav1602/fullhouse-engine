"""Builds corpus_2027.jsonl.gz: run `fmt_run.py V1 record` (hero = record/ev2g wrapper around frozen ev2g, 4 ghost tables x seeds 61-62 x 6 rotations,
400 hands, 2027 engine; the wrapper writes corpus/<pid>.jsonl), then merge: every line {"m": match id, "state": request} into corpus_2027.jsonl.gz and delete corpus/."""
import glob, gzip
from pathlib import Path
H = Path(__file__).resolve().parent
with gzip.open(H / "corpus_2027.jsonl.gz", "wt") as o:
    for f in sorted(glob.glob(str(H / "corpus" / "*.jsonl"))):
        o.write(Path(f).read_text())
