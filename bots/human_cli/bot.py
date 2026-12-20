"""The human seat: you play, in a terminal, against bots. ONE implementation for both ways of running it.

1. As a bot under a runner (season 1 way, from the repo root):
       python3 sandbox/match.py bots/human_cli/bot.py bots/skantbot8/bot.py --hands 20
   decide() talks to you through /dev/tty (CONIN$/CONOUT$ on Windows), shows the spot, reads your move, and on the old
   runner's `hand_complete` message prints the end-of-hand review (every player's cards: set HUMAN_CLI_REVEAL=0 to show
   only showdown cards) and waits for ENTER. Set ACTION_TIMEOUT high (e.g. 999999) so the runner does not fold for you.
   It needs a real terminal: from a script, wrap it in `script -qc "..." /dev/null`.

2. As a library for a launcher (season 2: season2-handoff/tools/play.py): import this file and build
   `HumanSeat(inp, out, ...)` with any input function `inp(prompt) -> str` and output function `out(text)`; the launcher
   calls act(state) for each action_request, show_action()/show_street() for what the bots do, review(summary) after each
   hand (summary has the shape of the old `hand_complete` message), score_line() and session_summary().

Keys: f fold, k/ch check, c/ca call, r 600 (or b 600, r600) raise TO 600, a all-in, ? help, q quit.
Nothing here shows a bot's cards during a hand. Standard library only.
"""
import json
import os
import sys

BB = 100
SUITS_SYM = {"s": "♠", "h": "♥", "d": "♦", "c": "♣"}
POS_LONG = {"BTN": "button", "BTN/SB": "button and small blind", "SB": "small blind", "BB": "big blind",
            "UTG": "under the gun", "HJ": "hijack", "CO": "cutoff"}
HELP = """  f        fold
  k or ch  check (only when nothing is owed)
  c or ca  call (checks if nothing is owed)
  r 600    raise TO 600 in total this street (b 600 also works)
  a        all-in
  ?        this help
  q        quit and see the session summary"""


class Quit(Exception):
    pass


# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------

def utf8_ok():
    enc = (getattr(sys.stdout, "encoding", None) or "").lower().replace("-", "")
    return enc.startswith("utf")


class Fmt:
    def __init__(self, ascii_only=None, color=False):
        self.ascii = (not utf8_ok()) if ascii_only is None else ascii_only
        self.color = color

    def card(self, c):
        r, s = c[0], c[1]
        t = ("10" if r == "T" else r) + (s if self.ascii else SUITS_SYM[s])
        return "\033[31m" + t + "\033[0m" if self.color and s in "hd" else t

    def cards(self, cs):
        return " ".join(self.card(c) for c in cs) if cs else "-"

    def b(self, t):
        return "\033[1m" + t + "\033[0m" if self.color else t


def n(x):
    return format(int(x), ",")


def pos_names(num):
    if num == 2:
        return ["BTN/SB", "BB"]
    base = ["BTN", "SB", "BB", "UTG", "HJ", "CO"]
    return base[:num] if num <= 6 else base[:3] + ["P%d" % i for i in range(num - 3)]


def describe(act, amt):
    if act == "fold":
        return "folds"
    if act == "check":
        return "checks"
    if act == "call":
        return "calls %s" % n(amt)
    if act == "raise":
        return "raises to %s" % n(amt)
    if act == "all_in":
        return "is all-in (%s total this street)" % n(amt)
    if act == "small_blind":
        return "posts small blind %s" % n(amt)
    if act == "big_blind":
        return "posts big blind %s" % n(amt)
    return "%s %s" % (act, amt)


def who_does(who, act, amt, me_ids=("you",)):
    t = describe(act, amt)
    if who in me_ids:
        w, _, rest = t.partition(" ")
        w = {"folds": "fold", "checks": "check", "calls": "call", "raises": "raise", "posts": "post", "is": "are"}.get(w, w)
        return ("you %s %s" % (w, rest)).strip()
    return "%s %s" % (who, t)


def positions(state):
    """seat -> position name, from the blinds at the top of the action log (works for both runners)."""
    num = len(state["players"])
    blinds = [e for e in state.get("action_log", []) if e.get("action") in ("small_blind", "big_blind")][:2]
    sb = next((e["seat"] for e in blinds if e["action"] == "small_blind"), None)
    if sb is None:
        return {p["seat"]: "?" for p in state["players"]}
    dealer = sb if num == 2 else (sb - 1) % num
    names = pos_names(num)
    return {(dealer + k) % num: names[k] for k in range(num)}


# ---------------------------------------------------------------------------
# Reading a move
# ---------------------------------------------------------------------------

def parse_command(text, st):
    """-> (action dict or None, message). Never raises. Accepts f k c r b a (+ the season 1 spellings ch ca fold ...)."""
    t = (text or "").strip().lower().replace(",", "")
    if not t:
        return None, "Type f, k, c, r <amount>, a, ? for help or q to quit."
    owed = st["amount_owed"]
    stack = st["your_stack"]
    bet = st["your_bet_this_street"]
    maxto = stack + bet
    minto = st["min_raise_to"]
    tokens = t.split()
    word = tokens[0]
    rest = word[1:] if word[1:].isdigit() else " ".join(tokens[1:])
    if word in ("f", "fold"):
        return {"action": "fold"}, ""
    if word in ("k", "ch", "check"):
        if owed == 0:
            return {"action": "check"}, ""
        return None, "You owe %s, so you cannot check. Use c to call %s or f to fold." % (n(owed), n(min(owed, stack)))
    if word in ("c", "ca", "call"):
        return ({"action": "check"} if owed == 0 else {"action": "call"}), ""
    if word in ("a", "all", "allin", "all-in", "all_in", "jam", "shove"):
        return {"action": "all_in"}, ""
    if word[0] in ("r", "b") and (word in ("r", "b", "raise", "bet") or word[1:].isdigit()):
        if minto > maxto:
            return None, "You cannot make a full raise with %s chips. Use a to go all-in, c to call, or f." % n(stack)
        if not rest:
            return None, "Raise to how much? Example: r %s  (minimum %s, maximum %s)." % (n(minto), n(minto), n(maxto))
        try:
            amt = int(float(rest.split()[0]))
        except ValueError:
            return None, "'%s' is not a number. Example: r %s" % (rest, n(minto))
        if amt < minto:
            return None, "Too small. The minimum raise-to is %s." % n(minto)
        if amt > maxto:
            return None, "You only have %s in total (maximum raise-to %s). Use a for all-in." % (n(stack), n(maxto))
        return {"action": "raise", "amount": amt}, ""
    return None, "I did not understand '%s'. Keys: f fold, k check, c call, r 600 raise to 600, a all-in, ? help, q quit." % text.strip()


# ---------------------------------------------------------------------------
# The seat
# ---------------------------------------------------------------------------

class HumanSeat:
    def __init__(self, inp, out, fmt=None, reveal=False, my_id=None, full_log=False, bb=BB):
        self.inp = inp
        self.out = out
        self.f = fmt or Fmt()
        self.reveal = reveal
        self.my_id = my_id
        self.full_log = full_log          # review also prints the whole action log (the old runner shows nothing between turns)
        self.bb = bb
        self.hand_id = None
        self.hand_no = 0
        self.seen = 0                     # action_log entries already shown to the person
        self.stack0 = None
        self.start_stack = None
        self.stack = None
        self.played = 0
        self.nets = []

    def say(self, t=""):
        self.out(t)

    def dn(self, b):
        return "you" if b == self.my_id else b

    # -- start of a hand -----------------------------------------------------
    def begin_hand(self, state, hand_no=None, limit=None, my_id=None):
        """Header: button, your position, blinds. `state` is any state of the hand that has players and action_log."""
        if my_id:
            self.my_id = my_id
        if state["hand_id"] == self.hand_id:
            return
        self.hand_id = state["hand_id"]
        self.hand_no = hand_no if hand_no is not None else self.hand_no + 1
        pos = positions(state)
        by_seat = {p["seat"]: p["bot_id"] for p in state["players"]}
        mine = next((p for p in state["players"] if p["bot_id"] == self.my_id), None)
        if mine is not None:
            self.start_stack = mine["stack"] + mine["bet_this_street"]
            if self.stack0 is None:
                self.stack0 = self.start_stack
        blinds = [e for e in state.get("action_log", []) if e.get("action") in ("small_blind", "big_blind")][:2]
        self.say("")
        self.say(self.f.b("=" * 14 + (" Hand %d of up to %d " % (self.hand_no, limit) if limit else " Hand %d " % self.hand_no) + "=" * 14))
        if mine is not None:
            btn = next((s for s, p in pos.items() if p in ("BTN", "BTN/SB")), None)
            self.say("Button: %s.  You are %s (%s)." % (self.dn(by_seat.get(btn, "?")), pos[mine["seat"]],
                                                       POS_LONG.get(pos[mine["seat"]], pos[mine["seat"]])))
        if len(blinds) == 2:
            parts = []
            for e in blinds:
                b = by_seat[e["seat"]]
                parts.append("%s post%s %d" % (self.dn(b), "" if b == self.my_id else "s", e["amount"]))
            self.say("Blinds: " + ", ".join(parts) + ".")
        self.seen = 0
        self.marks = []

    def show_street(self, street, board, pot):
        self.say("--- %s  %s   pot %s" % (street.upper(), self.f.cards(board), n(pot)))

    def show_action(self, who, action, amount):
        self.say("  " + who_does("you" if who == self.my_id else who, action, amount))

    def warn(self, who, text):
        self.say("  !! WARNING %s: %s" % (who, text))

    # -- your turn -----------------------------------------------------------
    def view(self, st):
        f = self.f
        pos = positions(st)
        self.say("")
        self.say(f.b("Your cards: %s      Board: %s" % (f.cards(st["your_cards"]),
                                                       f.cards(st["community_cards"]) if st["community_cards"] else "(none yet)")))
        self.say("Pot %s.  To call: %s.  You have %s behind (already %s in this round)." % (
            n(st["pot"]), n(st["amount_owed"]), n(st["your_stack"]), n(st["your_bet_this_street"])))
        self.say("  seat  player        pos     stack   bet   status")
        for p in st["players"]:
            status = {"active": "in", "all_in": "all-in", "folded": "folded", "busted": "all-in"}.get(p["state"], p["state"])
            self.say("  %s%-4d %-12s %-6s %7s %5s   %s" % (
                ">" if p["seat"] == st["seat_to_act"] else " ", p["seat"], self.dn(p["bot_id"]), pos.get(p["seat"], "?"),
                n(p["stack"]), n(p["bet_this_street"]) if p["bet_this_street"] else "-", status))
        by_seat = {p["seat"]: p["bot_id"] for p in st["players"]}
        marks = st.get("action_streets")           # optional, from a launcher that knows the street of every action
        log = st.get("action_log", [])
        self.say("  This hand:")
        if marks and len(marks) == len(log):
            groups = {}
            for e, s in zip(log, marks):
                groups.setdefault(s, []).append(self._short(by_seat, e))
            for s in ("preflop", "flop", "turn", "river"):
                if s in groups:
                    self.say("    %-8s %s" % (s, "; ".join(groups[s])))
        else:                                     # old runner: no street marks, so one line in order; | = you last looked here
            items = [self._short(by_seat, e) for e in log]
            if 0 < self.seen < len(items):
                items.insert(self.seen, "|")
            self.say("    " + "; ".join(items))
        self.seen = len(log)

    def _short(self, by_seat, e):
        who = self.dn(by_seat.get(e.get("seat"), "seat%s" % e.get("seat")))
        return who_does(who, e["action"], e.get("amount", 0)).replace("posts small blind", "SB").replace(
            "post small blind", "SB").replace("posts big blind", "BB").replace("post big blind", "BB")

    def act(self, st):
        """Show the spot and return a validated action dict. Raises Quit (typed q) or EOFError (input closed)."""
        if self.my_id is None:
            self.my_id = st["players"][st["seat_to_act"]]["bot_id"]
        self.begin_hand(st)
        self.stack = st["your_stack"] + st["your_bet_this_street"]
        self.view(st)
        owed, stack, bet = st["amount_owed"], st["your_stack"], st["your_bet_this_street"]
        minto, maxto = st["min_raise_to"], stack + bet
        rng = ("Raise to between %s and %s (%s = all-in)." % (n(minto), n(maxto), n(maxto))) if minto <= maxto else \
            "You cannot make a full raise; all-in (a) puts in %s." % n(maxto)
        first = "k check" if owed == 0 else "c call %s" % n(min(owed, stack))
        self.say("  " + rng)
        prompt = "Your move [f fold | %s | r <to> | a all-in | ? help | q quit] > " % first
        while True:
            txt = self.inp(prompt)
            low = (txt or "").strip().lower()
            if low in ("q", "quit", "exit"):
                raise Quit()
            if low in ("?", "h", "help"):
                self.say(HELP)
                self.say("  " + rng)
                continue
            act, msg = parse_command(txt, st)
            if act is not None:
                return act
            self.say("  ! " + msg)

    # -- end of a hand ---------------------------------------------------------
    def review(self, s):
        """End-of-hand review. `s` has the shape of the old runner's hand_complete message (see sandbox/match.py)."""
        f = self.f
        final = s.get("final_stacks", {})
        ids = list(final)
        board = s.get("community_cards", [])
        shown = s.get("revealed_cards", {})
        allc = s.get("all_hole_cards", {})
        strengths = s.get("hand_strengths", {})
        showdown = s.get("showdown", bool(shown))
        self.say("--- %s   board: %s" % ("Showdown" if showdown else "Hand over", f.cards(board)))
        if showdown:
            for b in ids:
                if b in shown:
                    self.say("  %-12s %s   %s" % (self.dn(b), f.cards(shown[b]), strengths.get(b, "")))
        agg = {}
        for w in s.get("winners", []):
            agg[w["bot_id"]] = agg.get(w["bot_id"], 0) + w["amount"]
        for b, amt in agg.items():
            self.say("  %s %s %s%s" % ("You" if b == self.my_id else b, "win" if b == self.my_id else "wins", n(amt),
                                       "" if showdown else " (everyone else folded)"))
        if self.reveal and allc:
            folded = {ids[e["seat"]] for e in s.get("action_log", []) if e.get("action") == "fold" and e["seat"] < len(ids)}
            self.say("  Cards this hand: " + ", ".join("%s %s%s" % (self.dn(b), f.cards(allc.get(b, [])), " (folded)" if b in folded else "")
                                                      for b in ids if b in allc))
        if self.full_log and s.get("events"):
            self.say("  Action log:")
            cur = None
            for e in s["events"]:
                street = e.get("street", "").upper()
                if e.get("type") == "street_start" or (e.get("type") in ("blind", "action") and street != cur):
                    if street != cur:
                        cur = street
                        self.say("    --- %s%s" % (street, (" " + f.cards(e["community_cards"])) if e.get("community_cards") else ""))
                if e.get("type") in ("blind", "action"):
                    self.say("      " + who_does(self.dn(e.get("bot_id", "?")), e["action"], e.get("amount", 0)))
        for b in ids:
            if final[b] == 0 and b != self.my_id:
                self.say("  %s is out of chips." % b)
        mine = final.get(self.my_id)
        if mine is None:
            return
        start = (s.get("start_stacks") or {}).get(self.my_id, self.start_stack)
        if self.stack0 is None:
            self.stack0 = start
        self.stack = mine
        self.played += 1
        if start is not None:
            self.nets.append((self.hand_no, mine - start, s.get("pot", 0)))
        self.say(self.score_line())

    def score_line(self):
        if self.stack0 is None or self.stack is None or not self.played:
            return ""
        total = self.stack - self.stack0
        return "Score: your stack %s | net %+.1f BB (%s%s) | hands %d | %+.1f BB/100" % (
            n(self.stack), total / self.bb, "+" if total >= 0 else "-", n(abs(total)), self.played, total / self.bb / self.played * 100)

    def session_summary(self, end_reason, final_stacks=None, extra=()):
        total = (self.stack - self.stack0) if self.stack is not None and self.stack0 is not None else 0
        self.say("")
        self.say(self.f.b("=" * 14 + " Session summary " + "=" * 14))
        self.say("Ended because: %s." % end_reason)
        self.say("Hands played: %d.  Your stack: %s (started %s).  Net: %+d chips = %+.1f BB." % (
            self.played, n(self.stack or 0), n(self.stack0 or 0), total, total / self.bb))
        if self.played:
            self.say("BB/100: %+.1f" % (total / self.bb / self.played * 100))
            won = sorted([x for x in self.nets if x[1] > 0], key=lambda x: -x[1])[:3]
            lost = sorted([x for x in self.nets if x[1] < 0], key=lambda x: x[1])[:3]
            self.say("Biggest pots won:  " + (", ".join("hand %d (+%s)" % (h, n(v)) for h, v, _ in won) or "none"))
            self.say("Biggest pots lost: " + (", ".join("hand %d (-%s)" % (h, n(-v)) for h, v, _ in lost) or "none"))
        if final_stacks:
            self.say("Final stacks: " + ", ".join("%s %s" % (self.dn(b), n(v)) for b, v in final_stacks.items()))
        for line in extra:
            self.say(line)


# ---------------------------------------------------------------------------
# Saved hands (the launcher's history lines), printed in readable form
# ---------------------------------------------------------------------------

def format_saved_hand(rec, out, fmt=None, me="human"):
    fmt = fmt or Fmt()
    out(fmt.b("Hand %d   (%s, seed %s, hand seed %s)" % (rec["hand"], rec["hand_id"], rec["session_seed"], rec["seed"])))
    out("Seats:")
    for s in rec["seats"]:
        out("  seat %d  %-12s %-6s start %s   cards %s" % (s["seat"], s["id"], s["position"], n(s["stack_start"]),
                                                          fmt.cards(rec["hole_cards"][s["id"]])))
    cur = None
    for a in rec["actions"]:
        if a["street"] != cur:
            cur = a["street"]
            k = {"preflop": 0, "flop": 3, "turn": 4, "river": 5}[cur]
            out("-- %s %s" % (cur.upper(), fmt.cards(rec["board"][:k]) if k else ""))
        extra = ("   [raw reply %s]" % json.dumps(a["raw"])) if "raw" in a else ""
        extra += ("   !! " + a["warning"]) if "warning" in a else ""
        out("  %s%s" % (who_does("you" if a["id"] == me else a["id"], a["action"], a["amount"]), extra))
    out("-- Board: %s" % fmt.cards(rec["board"]))
    if rec["showdown"]:
        for b, cs in rec["revealed"].items():
            out("  showdown %-12s %s  %s" % (b, fmt.cards(cs), rec["hand_strengths"].get(b, "")))
    out("-- Result: " + ", ".join("%s %+d" % (b, v["net"]) for b, v in rec["result"].items()))


# ---------------------------------------------------------------------------
# Season 1 way: a bot under the runner, talking through the terminal device
# ---------------------------------------------------------------------------

_IO = {"inp": None, "out": None}      # set_io() replaces these (tests); otherwise the terminal device, opened once
_TTY = {}
_SEAT = []
_QUIT = []


def set_io(inp, out):
    """Replace the terminal for decide() (scripted tests). Resets the seat."""
    _IO["inp"], _IO["out"] = inp, out
    del _SEAT[:]
    del _QUIT[:]


def _tty():
    # opened ONCE and kept: reopening on every call throws away input the terminal had already buffered
    if not _TTY:
        _TTY["out"] = open('CONOUT$' if os.name == 'nt' else '/dev/tty', 'w', encoding='utf-8')
        _TTY["in"] = open('CONIN$' if os.name == 'nt' else '/dev/tty', 'r', encoding='utf-8')
    return _TTY["in"], _TTY["out"]


def _io():
    if _IO["inp"] is not None:
        return _IO["inp"], _IO["out"]

    def out(t=""):
        _, o = _tty()
        o.write(t + "\n")
        o.flush()

    def inp(prompt=""):
        i, o = _tty()
        o.write(prompt)
        o.flush()
        line = i.readline()
        if line == "":
            raise EOFError
        return line.rstrip("\n")
    return inp, out


def _seat():
    if not _SEAT:
        inp, out = _io()
        _SEAT.append(HumanSeat(inp, out, reveal=os.environ.get("HUMAN_CLI_REVEAL", "1") != "0", full_log=True))
    return _SEAT[0]


def decide(game_state):
    s = game_state
    if _QUIT:
        return {"action": "fold"} if s.get("type") != "hand_complete" else {}
    seat = _seat()
    try:
        if s.get("type") == "hand_complete":
            seat.review(s)
            seat.inp("Press [ENTER] to start the next hand...")
            return {}
        return seat.act(s)
    except EOFError:
        return {"action": "fold"}
    except Quit:
        _QUIT.append(1)
        seat.say("Quitting: your seat now folds every hand. Stop the match with Ctrl-C in the runner.")
        return {"action": "fold"} if s.get("type") != "hand_complete" else {}
