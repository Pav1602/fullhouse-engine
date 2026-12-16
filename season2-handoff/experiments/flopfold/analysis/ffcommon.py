"""Shared helpers for the flop-fold diagnosis: log loading, card reconstruction, hand classes, exact equity."""
import glob, importlib.util, itertools, json, re, sys
from pathlib import Path
S = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S))
import eval7
from bench.decks import deal

RANKS = "23456789TJQKA"
RI = {r: i for i, r in enumerate(RANKS)}
_card = {}
def C(s):
    c = _card.get(s)
    if c is None:
        c = _card[s] = eval7.Card(s)
    return c

def load_base_module():
    """The uninstrumented control bot as a module (pure functions: _narrow_range, equity_vs_range, ...)."""
    spec = importlib.util.spec_from_file_location("ctrl_base", str(S / "experiments/flopfold/ctrl/bot.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m._budget_expired = lambda: False
    return m

HID = re.compile(r"ff_(\w+?)_s(\d+)_r(\d+)_h(\d+)$")

def load_records(logdir):
    out = []
    for f in sorted(glob.glob(str(logdir) + "/*.jsonl")):
        for line in open(f):
            d = json.loads(line)
            if "error" in d:
                raise RuntimeError(d)
            t, seed, rot, hn = HID.match(d["hand_id"]).groups()
            d.update(table=t, seed=int(seed), rot=int(rot), hand_num=int(hn))
            out.append(d)
    out.sort(key=lambda d: (d["table"], d["seed"], d["rot"], d["hand_num"], len(d["log"])))
    return out

def attach_cards(rec):
    """Reconstruct every alive player's hole cards (seat = index in alive list) and the full board; verify against the log."""
    n = len(rec["players"])
    dl = deal(rec["seed"], rec["hand_num"], n)
    rec["all_hole"] = dl["hole"]
    rec["full_board"] = dl["board"]
    ok = sorted(dl["hole"][rec["seat"]]) == sorted(rec["hole"]) and dl["board"][:len(rec["board"])] == rec["board"]
    rec["cards_ok"] = ok
    return ok

def live_opponents(rec):
    return [p[0] for p in rec["players"] if not p[2] and p[0] != rec["seat"]]

def bettor_seat(rec):
    return rec["agg_seat"]

def archetype(bot_id):
    m = re.match(r"nlhe6-(\w+?)-e\d", bot_id or "")
    return m.group(1) if m else bot_id

# ---- hand classes (same function for hero, bettor and sampled assumed-range combos) -------------
CLASSES = ["two_pair_plus", "overpair", "top_pair", "mid_bottom_pair", "draw", "ace_high", "nothing"]

def _straight_draw(ranks_all, hole_ranks):
    rs = set(ranks_all)
    if 12 in rs:
        rs = rs | {-1}
    hs = set(hole_ranks)
    if 12 in hs:
        hs = hs | {-1}
    for add in range(-1, 13):
        if add in rs:
            continue
        s2 = rs | {add}
        for lo in range(-1, 9):
            win = set(range(lo, lo + 5))
            if win <= s2 and add in win and (win & hs):
                return True
    return False

def classify(hole, board):
    hr = [RI[c[0]] for c in hole]
    br = [RI[c[0]] for c in board]
    cards = [C(c) for c in list(hole) + list(board)]
    cat = eval7.handtype(eval7.evaluate(cards)) if len(cards) >= 5 else None
    pp = hr[0] == hr[1]
    nm = sum(1 for r in hr if r in br)
    if cat in ("Straight", "Flush", "Full House", "Quads", "Straight Flush"):
        return "two_pair_plus"
    if pp and hr[0] in br:
        return "two_pair_plus"
    if not pp and nm == 2:
        return "two_pair_plus"
    if nm >= 1 and any(br.count(r) >= 2 for r in hr if r in br):
        return "two_pair_plus"          # trips with a paired board
    if pp:
        return "overpair" if hr[0] > max(br) else "mid_bottom_pair"
    if nm == 1:
        r = [x for x in hr if x in br][0]
        return "top_pair" if r == max(br) else "mid_bottom_pair"
    if len(board) < 5:
        suits = [c[1] for c in list(hole) + list(board)]
        for s in set(suits):
            if suits.count(s) == 4 and any(c[1] == s for c in hole):
                return "draw"
        if _straight_draw(hr + br, hr):
            return "draw"
    return "ace_high" if 12 in hr else "nothing"

# ---- exact equity by enumeration ----------------------------------------------------------------
def exact_equity(hero, opps, board):
    """Equity of hero vs the given opponent hole hands (all must go to showdown), exact over remaining board cards."""
    used = set(hero) | set(board) | {c for o in opps for c in o}
    deck = [r + s for r in RANKS for s in "shdc" if (r + s) not in used]
    need = 5 - len(board)
    h = [C(c) for c in hero]
    os_ = [[C(c) for c in o] for o in opps]
    b0 = [C(c) for c in board]
    tot = 0.0
    n = 0
    for ext in itertools.combinations(deck, need):
        fb = b0 + [C(c) for c in ext]
        hs = eval7.evaluate(h + fb)
        best = max(eval7.evaluate(o + fb) for o in os_)
        if hs > best:
            tot += 1.0
        elif hs == best:
            k = 1 + sum(1 for o in os_ if eval7.evaluate(o + fb) == hs)
            tot += 1.0 / k
        n += 1
    return tot / n
