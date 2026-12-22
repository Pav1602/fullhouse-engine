#!/usr/bin/env python3
"""Launcher for playing against our bots on the season 2 bench's engine. The human seat itself (what you see, what you
type, the end-of-hand review) is last season's bots/human_cli/bot.py, improved; this file only sets the table up.

    .venv/bin/python tools/play.py                       # heads-up against the release candidate, 50 hands
    .venv/bin/python tools/play.py --table 6max          # you + our bot + four house bots
    .venv/bin/python tools/play.py --replay results/play/<file>.jsonl --hand 3

Engine and calls match the bench: engine/game.py (PokerEngine) driven like sandbox/match.py:run_match (same dealer
rotation, per-hand seed `seed*1000003 + hand_num`, `match_action_log` of the last 200 actions, warm-up call), bots wrapped by
bench/seedshim.py and run in-process by bench/inproc.py. The human is not a bot: the seat asks the terminal, and the human's
actions go into the match log under the bot id "human". After each hand the seat gets a summary shaped like the old
`hand_complete` message; bots never do.

SAFETY: bots run in the host process, so only code from the team's own folders (ALLOWED_ROOTS, bots/skantbot*) or a path
vouched for with --i-wrote-this is loaded, never the third-party pool folders (DENIED_NAMES). Nothing here opens files under
pool/forecast.
"""
import argparse
import copy
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

S2 = Path(__file__).resolve().parent.parent
REPO = S2
if str(S2) not in sys.path:
    sys.path.insert(0, str(S2))

FROZEN = S2 / "results" / "experiments" / "ev3" / "frozen"
HOUSE = S2 / "pool" / "house"
HOUSE_FAMILY = S2 / "pool" / "house_family"
SEASON1_BOTS = REPO / "bots"
PLAY_OUT = S2 / "results" / "play"

ALLOWED_ROOTS = [FROZEN, HOUSE, HOUSE_FAMILY]          # plus REPO/bots/skantbot*  (checked in check_path)
DENIED_NAMES = ["src", "candidates", "forecast", "virtual", "qual"]   # under S2/pool/, plus anything named staged*

DEFAULT_BOT = "v1"
NAMED = {"v1": "ev11", "skantbot2-v1": "ev11", "rc": "ev8u", "v2c1": "ev14a", "skantbot2-v2-candidate-1": "ev14a", "v2c2": "ev16r", "skantbot2-v2-candidate-2": "ev16r", "v2": "ev16r", "skantbot2-v2": "ev16r"}     # named builds -> frozen folder (v1 = the build that passed the final test, 20 Dec 2026)
DEFAULT_MIX = ["tight", "loose", None, "aggressive", "station"]     # None = the --bot seat
HUMAN = "human"
MATCH_LOG_MAX = 200


def _load_seat():
    spec = importlib.util.spec_from_file_location("human_seat", str(SEASON1_BOTS / "human_cli" / "bot.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


H = _load_seat()


def label_bets(entries):
    """Display only: the first raise on a flop/turn/river street (no bet before it) is a bet. Returns copies; the saved record keeps the engine's words.
    Before the flop the blinds are a bet, so a first voluntary raise there stays a raise."""
    out, opened = [], set()
    for e in entries:
        e = dict(e)
        st = e.get("street")
        if st and st != "preflop":
            if e.get("action") == "raise" and st not in opened:
                e["action"] = "bet"
            if e.get("action") in ("raise", "bet", "all_in"):
                opened.add(st)
        out.append(e)
    return out


def min_line(st):
    """The smallest legal bet or raise, read from the engine's own state (min_raise_to, current_bet)."""
    minto = st.get("min_raise_to")
    maxto = st["your_stack"] + st["your_bet_this_street"]
    if minto is None or not st.get("can_raise", True) or minto > maxto:
        return None
    if st["street"] != "preflop" and not st.get("current_bet"):
        return "  Smallest legal bet: %s (type b %d)." % (H.n(minto), minto)
    return "  Smallest legal raise: to %s (type r %d)." % (H.n(minto), minto)


# ---------------------------------------------------------------------------
# Path guard and bot names
# ---------------------------------------------------------------------------

def _under(p, root):
    p, root = os.path.normcase(str(p)), os.path.normcase(str(root))
    return p == root or p.startswith(root + os.sep)


def denied_reason(path):
    """Return a message if `path` lies under a third-party folder, else None. Path-only, never reads the folder."""
    cands = {os.path.abspath(str(path)), os.path.realpath(str(path))}
    pool = S2 / "pool"
    for c in cands:
        if _under(c, pool):
            top = os.path.relpath(c, str(pool)).split(os.sep)[0]
            if top in DENIED_NAMES or top.startswith("staged"):
                return ("REFUSED: %s is under pool/%s/, which holds other people's code. The play table runs bots "
                        "outside the sandbox container, so it will not load anything from there. Use the container "
                        "bench for those." % (path, top))
    return None


def check_path(path, i_wrote_this=False):
    """Resolved Path of an allowed bot location (folder with bot.py, or a bot .py file); ValueError with a clear message otherwise."""
    for p in (path, os.path.realpath(str(path))):
        msg = denied_reason(p)
        if msg:
            raise ValueError(msg)
    real = Path(os.path.realpath(str(path)))
    roots = list(ALLOWED_ROOTS) + (sorted(SEASON1_BOTS.glob("skantbot*")) if SEASON1_BOTS.is_dir() else [])
    if not (any(_under(real, os.path.realpath(str(r))) for r in roots) or i_wrote_this):
        raise ValueError("REFUSED: %s is not one of our own bot folders (results/experiments/ev3/frozen, pool/house, "
                         "pool/house_family, bots/skantbot*). If it is your own bot, add --i-wrote-this." % path)
    if not real.exists():
        raise ValueError("No such bot path: %s" % path)
    return real


def resolve_bot(name, i_wrote_this=False):
    """Short name or path -> (display_id, directory or file, is_ours_for_trace)."""
    s = NAMED.get(str(name), str(name))
    if not ((os.sep in s) or s.endswith(".py") or s.startswith(".") or s.startswith("~")):
        for root in (FROZEN, HOUSE, HOUSE_FAMILY):
            if (root / s / "bot.py").is_file():
                return s, check_path(root / s), root == FROZEN
        if (HOUSE / ("nlhe6-%s-e0" % s) / "bot.py").is_file():
            return s, check_path(HOUSE / ("nlhe6-%s-e0" % s)), False
        if s.startswith("skantbot") and (SEASON1_BOTS / s / "bot.py").is_file():
            return s, check_path(SEASON1_BOTS / s), True
        known = sorted(p.name for p in FROZEN.iterdir() if (p / "bot.py").is_file()) if FROZEN.is_dir() else []
        raise ValueError("Unknown bot name '%s'. Try: %s, skantbot8, tight, loose, aggressive, station, nit, maniac, neutral, "
                         "trapper, or a path to a bot.py." % (s, ", ".join(known[:8])))
    real = check_path(Path(os.path.expanduser(s)), i_wrote_this)
    if real.is_dir():
        if not (real / "bot.py").is_file():
            raise ValueError("No bot.py in %s" % s)
        return real.name, real, True
    if real.name == "bot.py":
        return real.parent.name, real.parent, True
    return real.stem, real, True          # a loose .py: copied to a temp folder as bot.py by make_dir


def make_dir(path, tmp_root):
    path = Path(path)
    if path.is_dir():
        return path
    d = Path(tempfile.mkdtemp(prefix="own_", dir=tmp_root))
    shutil.copy(path, d / "bot.py")
    return d


# ---------------------------------------------------------------------------
# Session
# ---------------------------------------------------------------------------

class Session:
    def __init__(self, seats, hands, seed, stack, table, pace, seat, input_fn, out, out_dir, shim=True):
        self.seats = seats                   # dicts: id, path (None = the human), trace, label
        self.ids = [s["id"] for s in seats]
        self.hands, self.seed, self.stack0, self.table, self.pace = hands, seed, stack, table, pace
        self.seat = seat                     # the HumanSeat from bots/human_cli/bot.py
        self.out = out
        self.stacks = {s["id"]: stack for s in seats}
        self.dealer = 0
        self.match_log = []
        self.warnings = 0
        self.bot_warnings = {}
        self.match_id = "play_%d" % seed
        self.tmp = tempfile.mkdtemp(prefix="play_")
        self.shim = shim
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y%m%d_%H%M%S")
        self.path = out_dir / ("%s_%s.jsonl" % (stamp, table))
        k = 1
        while self.path.exists():
            k += 1
            self.path = out_dir / ("%s_%s_%d.jsonl" % (stamp, table, k))
        self.procs = {}
        self.end_reason = ""
        self._load_bots()

    def _load_bots(self):
        from bench.inproc import InProcBot
        from bench.seedshim import make_shim
        for s in self.seats:
            if s["path"] is None:
                continue
            d = make_dir(s["path"], self.tmp)
            if self.shim:
                d = make_shim(d, s["id"], self.seed, Path(self.tmp) / "shims")
            self.procs[s["id"]] = InProcBot(s["id"], str(d))
        for p in self.procs.values():
            p.warmup()

    def close(self):
        for p in self.procs.values():
            try:
                p.stop()
            except Exception:
                pass
        shutil.rmtree(self.tmp, ignore_errors=True)

    def pause(self):
        if self.pace > 0:
            time.sleep(self.pace)

    def run(self):
        say = self.out
        say("Table: %s   seed %d   hands up to %d   stacks %s (%d BB)" % (self.table, self.seed, self.hands, H.n(self.stack0), self.stack0 // 100))
        for i, s in enumerate(self.seats):
            say("  seat %d: %s%s" % (i, "you" if s["path"] is None else s["id"], "" if s["path"] is None else "   (%s)" % s["label"]))
        say("Keys: f fold, k check, c call, r 600 raise to 600, a all-in, ? help, q quit.")
        try:
            for hand_num in range(self.hands):
                alive = [b for b in self.ids if self.stacks[b] > 0]
                if self.stacks[HUMAN] <= 0:
                    self.end_reason = "you are out of chips"
                    break
                if len(alive) < 2:
                    self.end_reason = "only one player is left"
                    break
                self.play_hand(hand_num, alive)
            else:
                self.end_reason = "hand limit reached"
        except (H.Quit, KeyboardInterrupt, EOFError):
            self.end_reason = "you quit"
            say("")
        extra = []
        if self.warnings:
            extra.append("Bot warnings during play: %d  %s" % (self.warnings, self.bot_warnings))
        if self.seat.played:
            extra.append("Hand history: %s" % self.path)
            extra.append("Show one hand again: .venv/bin/python tools/play.py --replay %s --hand N" % self.path)
        extra.append("Seed: %d  (same seed + same choices = same deals)" % self.seed)
        self.seat.session_summary(self.end_reason, self.stacks, extra)

    def play_hand(self, hand_num, alive):
        from engine.game import PokerEngine
        hand_no = hand_num + 1
        hand_id = "%s_h%04d" % (self.match_id, hand_num)
        hand_seed = self.seed * 1000003 + hand_num
        start = {b: self.stacks[b] for b in alive}
        engine = PokerEngine(hand_id=hand_id, bot_ids=alive, dealer_seat=self.dealer % len(alive),
                             starting_stacks=start, seed=hand_seed)
        names = H.pos_names(len(alive))
        pos_by_seat = {i: names[(i - engine.dealer_seat) % len(alive)] for i in range(len(alive))}
        st = engine.start_hand()
        st["match_action_log"] = self.match_log[-MATCH_LOG_MAX:]
        record = {"hand": hand_no, "hand_num": hand_num, "hand_id": hand_id, "session_seed": self.seed, "seed": hand_seed,
                  "table": self.table, "dealer_seat": engine.dealer_seat,
                  "seats": [{"seat": i, "id": b, "position": pos_by_seat[i], "stack_start": start[b],
                             "who": "human" if b == HUMAN else "bot"} for i, b in enumerate(alive)],
                  "hole_cards": {p.bot_id: [str(c) for c in p.hole_cards] for p in engine.players},
                  "actions": [], "match_log": [], "requests": []}
        for a in engine.action_log[:2]:
            record["actions"].append({"seat": a["seat"], "id": alive[a["seat"]], "street": "preflop",
                                      "action": a["action"], "amount": a["amount"]})
        self.seat.begin_hand(st, hand_no, self.hands, my_id=HUMAN)
        shown_street = "preflop"
        try:
            while st.get("type") == "action_request":
                seat = st["seat_to_act"]
                bid = alive[seat]
                if st["street"] != shown_street:
                    shown_street = st["street"]
                    self.seat.show_street(shown_street, st["community_cards"], st["pot"])
                warn = None
                if bid == HUMAN:
                    streets = [a["street"] for a in record["actions"]]
                    shown = label_bets([dict(e, street=sx) for e, sx in zip(st.get("action_log", []), streets)]) if len(streets) == len(st.get("action_log", [])) else st.get("action_log", [])
                    view = dict(st, action_streets=streets, action_log=shown)
                    ml = min_line(st)
                    if ml:
                        self.out(ml)
                    act = self.seat.act(view)
                else:
                    trace = next(s for s in self.seats if s["id"] == bid)["trace"]
                    if trace:
                        req = copy.deepcopy({k: v for k, v in st.items() if k != "match_action_log"})
                        req["match_action_log_len"] = len(st["match_action_log"])
                    act = self.procs[bid].act(st)
                    warn = self.check_bot_action(bid, act, st)
                    if trace:
                        record["requests"].append({"seat": seat, "id": bid, "request": req, "reply": act})
                entry = {"hand_num": hand_num, "seat": seat, "bot_id": bid, "action": act.get("action"), "amount": act.get("amount")}
                self.match_log.append(entry)
                record["match_log"].append(entry)
                nxt = engine.apply_action(seat, act)
                done = engine.action_log[-1]
                rec = {"seat": seat, "id": bid, "street": st["street"], "action": done["action"], "amount": done["amount"]}
                if bid != HUMAN and (act.get("action") != done["action"] or (act.get("amount") or 0) != done["amount"] or "error" in act):
                    rec["raw"] = act
                if warn:
                    rec["warning"] = warn
                record["actions"].append(rec)
                shown_act = label_bets([{"street": st["street"], "action": done["action"]}] if st["street"] != "preflop" and st.get("current_bet", 1) == 0 else [])
                self.seat.show_action(bid, shown_act[0]["action"] if shown_act else done["action"], done["amount"])
                if bid != HUMAN:
                    self.pause()
                st = nxt
                if st.get("type") == "action_request":
                    st["match_action_log"] = self.match_log[-MATCH_LOG_MAX:]
        except (H.Quit, KeyboardInterrupt, EOFError):
            self.out("(hand %d abandoned: it does not count)" % hand_no)
            raise H.Quit()
        # the same shape as the old runner's hand_complete message (sandbox/match.py of season 1); bots never get it
        summary = dict(st, all_hole_cards={p.bot_id: [str(c) for c in p.hole_cards] for p in engine.players}, start_stacks=start)
        for b in alive:
            self.stacks[b] = st["final_stacks"][b]
        net = {b: st["final_stacks"][b] - start[b] for b in alive}
        record.update({"board": st["community_cards"], "showdown": st["showdown"], "revealed": st["revealed_cards"],
                       "hand_strengths": st["hand_strengths"], "winners": st["winners"], "pot": st["pot"],
                       "result": {b: {"net": net[b], "stack_end": st["final_stacks"][b]} for b in alive}})
        with open(self.path, "a") as fh:
            fh.write(json.dumps(record, separators=(",", ":")) + "\n")
            fh.flush()
        self.seat.review(summary)
        self.dealer += 1

    def check_bot_action(self, bid, act, st):
        """What the engine will quietly change in a bot's reply, said out loud."""
        w = None
        a = str(act.get("action", "")).lower().strip()
        if "error" in act:
            w = "bot error '%s': the engine treats the reply as a fold" % act["error"]
        elif a not in ("fold", "check", "call", "raise", "all_in"):
            w = "unknown action %r: the engine folds" % act.get("action")
        elif a == "check" and st["amount_owed"] > 0:
            w = "check while owing %d: the engine turns it into a call" % st["amount_owed"]
        elif a == "raise":
            try:
                amt = int(act.get("amount") or 0)
            except (TypeError, ValueError):
                amt = 0
            if amt < st["min_raise_to"]:
                w = "raise to %d is below the minimum %d: the engine raises to the minimum" % (amt, st["min_raise_to"])
            elif amt - st["your_bet_this_street"] > st["your_stack"]:
                w = "raise to %d is more than the stack: the engine makes it all-in" % amt
        if w:
            self.warnings += 1
            self.bot_warnings[bid] = self.bot_warnings.get(bid, 0) + 1
            self.seat.warn(bid, w)
        return w


# ---------------------------------------------------------------------------
# Replay
# ---------------------------------------------------------------------------

def rebuild_match_log(lines, i):
    """The match_action_log a bot saw at the start of hand index i (0-based line), from the saved per-hand entries."""
    log = []
    for rec in lines[:i]:
        log.extend(rec.get("match_log", []))
    return log[-MATCH_LOG_MAX:]


def replay(path, hand, out=print, fmt=None):
    with open(path) as fh:
        recs = [json.loads(x) for x in fh if x.strip()]
    rec = next((r for r in recs if r["hand"] == hand), None)
    if rec is None:
        out("No hand %d in %s (it has hands %s)." % (hand, path, ", ".join(str(r["hand"]) for r in recs) or "none"))
        return 1
    rec = dict(rec, actions=label_bets(rec.get("actions", [])))
    H.format_saved_hand(rec, out, fmt or H.Fmt(), me=HUMAN)
    if rec.get("requests"):
        out("   (%d bot requests saved with this hand; match log before it: %d entries)" % (
            len(rec["requests"]), len(rebuild_match_log(recs, recs.index(rec)))))
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _default_input(prompt):
    s = input(prompt)
    if not sys.stdin.isatty():
        print(s)
    return s


def build_parser():
    ap = argparse.ArgumentParser(prog="play.py", description="Play poker against our bots in the terminal.")
    ap.add_argument("--table", choices=["hu", "6max"], default="hu", help="hu = heads-up (default), 6max = six players")
    ap.add_argument("--bot", default=DEFAULT_BOT, help="our bot: v1 (default, skantbot2 v1 = ev11), v2c1 (skantbot2 v2 candidate 1 = ev14a, 21 Dec 2026), v2c2 (skantbot2 v2 candidate 2 = ev16r, 21 Dec 2026), v2 (skantbot2 v2 = ev16r, declared 22 Dec 2026), rc (the earlier release candidate = ev8u), skantbot8, or a path to a bot.py")
    ap.add_argument("--opponents", default=None, help="comma list for the other seats, e.g. ev8u,ev8u,ev8u,ev8u,ev8u")
    ap.add_argument("--hands", type=int, default=50)
    ap.add_argument("--seed", type=int, default=None, help="deck seed (default: time-based, printed)")
    ap.add_argument("--stack", type=int, default=10000, help="starting chips for everyone (blinds are 50/100)")
    ap.add_argument("--pace", type=float, default=0.3, help="seconds to pause after each bot action")
    ap.add_argument("--reveal", action="store_true", help="show every player's cards after each hand")
    ap.add_argument("--color", action="store_true")
    ap.add_argument("--ascii", action="store_true", help="suits as letters (s h d c)")
    ap.add_argument("--i-wrote-this", action="store_true", help="allow a bot path outside our own folders (your own bot only)")
    ap.add_argument("--out-dir", default=str(PLAY_OUT), help=argparse.SUPPRESS)
    ap.add_argument("--no-shim", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--replay", default=None, help="print a saved hand from a history file (with --hand N)")
    ap.add_argument("--hand", type=int, default=1)
    return ap


def build_seats(a):
    need = 1 if a.table == "hu" else 5
    if a.opponents:
        names = [x.strip() for x in a.opponents.split(",") if x.strip()]
        if len(names) != need:
            raise ValueError("--table %s needs %d opponent(s) in --opponents, you gave %d." % (a.table, need, len(names)))
    elif a.table == "hu":
        names = [a.bot]
    else:
        names = [a.bot if x is None else x for x in DEFAULT_MIX]
    seats = [{"id": HUMAN, "path": None, "trace": False, "label": "you"}]
    used = {HUMAN}
    for nm in names:
        sid, d, ours = resolve_bot(nm, a.i_wrote_this)
        base, k = sid, 1
        while sid in used:
            k += 1
            sid = "%s_%d" % (base, k)
        used.add(sid)
        house = d.is_relative_to(HOUSE) or d.is_relative_to(HOUSE_FAMILY)
        seats.append({"id": sid, "path": d, "trace": ours, "label": "our bot" if ours and nm == a.bot else ("house bot" if house else "our bot" if ours else "bot")})
    return seats


def main(argv=None, input_fn=None, out=None):
    out = out or (lambda t="": print(t, flush=True))
    a = build_parser().parse_args(argv)
    fmt = H.Fmt(ascii_only=a.ascii or None, color=a.color)
    if a.replay:
        return replay(a.replay, a.hand, out, fmt)
    try:
        seats = build_seats(a)
    except ValueError as e:
        out(str(e))
        return 2
    seed = a.seed if a.seed is not None else int(time.time() * 1000) % 1_000_000
    seat = H.HumanSeat(input_fn or _default_input, out, fmt=fmt, reveal=a.reveal, my_id=HUMAN, bb=100)
    sess = Session(seats, a.hands, seed, a.stack, a.table, a.pace, seat, input_fn, out, a.out_dir, shim=not a.no_shim)
    main.last_session = sess
    try:
        sess.run()
    finally:
        sess.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
