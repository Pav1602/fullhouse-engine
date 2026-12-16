"""Contract check: a bot may depend only on what the real contest sandbox sends.

  .venv/bin/python bench/contract/contract.py check bots/<name>/bot.py [--hands N]

What the real sandbox sends (schema.json, derived from official matches):
  warmup          {"type": "warmup"}   once, before hand 1
  action_request  the keys listed in schema.json
Nothing else. In particular `hand_complete` is never sent (sandbox/match.py:290).

Three checks:
  check_bot_static   AST scan: keys read, message types compared, output/file writes, banned constructs
  check_bot_dynamic  runs the bot in-process on recorded real messages through key-recording proxies
  run_validator      the official sandbox/validator.py verdict (subprocess)

LIMITS OF THE STATIC CHECK (it is a heuristic, not a proof). It cannot see:
  * keys built at runtime (state[k], state[prefix + "x"], getattr, **state, json round trips);
  * messages reached through containers, closures, class attributes it cannot name
    (only `self.attr = <message part>` style assignments are followed, by attribute name);
  * code in other modules/files, exec/eval strings, or bots that import helper files;
  * `.items()/.values()/iteration over a dict`: tracked as "unknown path", checked only by key name;
  * whether a branch is ever reached. A flagged key may sit in dead code; an unflagged one may not.
The dynamic check closes part of that gap (it sees real reads) but only for the messages replayed.
"""
import argparse
import ast
import contextlib
import copy
import gzip
import importlib.util
import io
import json
import os
import random
import subprocess
import sys
from pathlib import Path

S2 = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SCHEMA_PATH = HERE / "schema.json"
SAMPLE_PATH = HERE / "sample_messages.jsonl.gz"
SCHEMA_PATH_2027 = HERE / "schema_2027.json"            # derive_schema.py --engine 2027
SAMPLE_PATH_2027 = HERE / "sample_messages_2027.jsonl.gz"
ENGINES = ("2026", "2027")
VALIDATOR = S2 / "sandbox" / "validator.py"
ALLOWED_TYPES = {"action_request", "warmup"}


# --------------------------------------------------------------------------- schema

def load_schema(engine="2026"):
    return json.loads((SCHEMA_PATH_2027 if engine == "2027" else SCHEMA_PATH).read_text())


def only_2027_paths():
    """Key paths the 2027 engine sends and the 2026 engine does not (small_blind, big_blind, can_raise).
    A bot may read them only with a fallback for when they are absent (contest engine may be either)."""
    return schema_paths(load_schema("2027")) - schema_paths(load_schema("2026"))


def schema_paths(schema=None):
    """Union of key paths of the message types a bot is allowed to receive."""
    schema = schema or load_schema()
    paths = set()
    for mt in ALLOWED_TYPES:
        paths |= set(schema["message_types"].get(mt, {"keys": {}})["keys"])
    return paths


def _leaf_names(paths):
    return {p.rsplit(".", 1)[-1].replace("[]", "") for p in paths}


def _join(parent, key):
    return key if parent == "" else f"{parent}.{key}"


# --------------------------------------------------------------------------- static

def _load_validator_module():
    spec = importlib.util.spec_from_file_location("official_validator", VALIDATOR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _Taint:
    """Follow the incoming message through one module: names, loops, calls, returns."""

    UNKNOWN = "?"

    def __init__(self, tree, obj_paths=()):
        self.tree = tree
        self.obj_paths = set(obj_paths) | {""}
        self.consts = {}
        for n in tree.body:
            if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str):
                for t in n.targets:
                    if isinstance(t, ast.Name):
                        self.consts[t.id] = n.value.value
        self.funcs = {}
        for n in ast.walk(tree):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.funcs.setdefault(n.name, []).append(n)
        self.param_paths = {}      # id(fn) -> {param: path}
        self.ret = {}              # fn name -> path
        self.attr = {}             # attribute name -> path
        self.reads = []            # (line, parent_path, key, how)
        self.type_compares = []    # (line, [values])
        self.unresolved = []       # (line, text)

    def const_str(self, n):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            return n.value
        if isinstance(n, ast.Name) and n.id in self.consts:
            return self.consts[n.id]
        return None

    def path(self, e, env):
        U = self.UNKNOWN
        if isinstance(e, ast.Name):
            return env.get(e.id)
        if isinstance(e, ast.Attribute):
            return self.attr.get(e.attr) if isinstance(e.value, ast.Name) else None
        if isinstance(e, ast.Subscript):
            p = self.path(e.value, env)
            if p is None:
                return None
            k = self.const_str(e.slice)
            if k is not None:
                return U if p == U else _join(p, k)
            if isinstance(e.slice, ast.Slice):
                return p
            return U if p == U else p + "[]"
        if isinstance(e, ast.BoolOp):
            for v in e.values:
                p = self.path(v, env)
                if p is not None:
                    return p
            return None
        if isinstance(e, ast.IfExp):
            return self.path(e.body, env) or self.path(e.orelse, env)
        if isinstance(e, (ast.ListComp, ast.GeneratorExp, ast.SetComp)):
            p = self.path(e.elt, env)
            if p and p.endswith("[]"):
                return p[:-2]
            return U if p else None
        if isinstance(e, ast.Call):
            f = e.func
            if isinstance(f, ast.Attribute):
                base = self.path(f.value, env)
                if base is not None:
                    if f.attr == "get" and e.args:
                        k = self.const_str(e.args[0])
                        if k is not None and base != U:
                            return _join(base, k)
                        return U
                    if f.attr in ("copy", "deepcopy"):
                        return base
                    return U
                name = f.attr
            elif isinstance(f, ast.Name):
                name = f.id
                if name in ("list", "tuple", "set", "sorted", "reversed", "dict", "copy", "deepcopy") and e.args:
                    return self.path(e.args[0], env)
                if name in ("next", "max", "min") and e.args:
                    a0 = e.args[0]
                    if isinstance(a0, (ast.GeneratorExp, ast.ListComp)):
                        return self.path(a0.elt, env)
                    p = self.path(a0, env)
                    if p is None:
                        return None
                    return p if p == self.UNKNOWN else p + "[]"
            else:
                return None
            if name in self.ret:
                return self.ret[name]
        return None

    def run(self, root_fn):
        self.param_paths[id(root_fn)] = {root_fn.args.args[0].arg: ""} if root_fn.args.args else {}
        for _ in range(12):
            before = (json.dumps(self.param_paths, sort_keys=True), json.dumps(self.ret, sort_keys=True),
                      json.dumps(self.attr, sort_keys=True))
            for fns in self.funcs.values():
                for fn in fns:
                    if id(fn) in self.param_paths:
                        self._analyze(fn, final=False)
            after = (json.dumps(self.param_paths, sort_keys=True), json.dumps(self.ret, sort_keys=True),
                     json.dumps(self.attr, sort_keys=True))
            if before == after:
                break
        for fns in self.funcs.values():
            for fn in fns:
                if id(fn) in self.param_paths:
                    self._analyze(fn, final=True)

    def _bind(self, target, p, env, it=None):
        U = self.UNKNOWN
        if isinstance(target, ast.Name):
            if p is not None:
                env[target.id] = p
        elif isinstance(target, ast.Attribute) and p is not None:
            self.attr[target.attr] = p
        elif isinstance(target, (ast.Tuple, ast.List)) and p is not None:
            elts = target.elts
            if it is not None and len(elts) == 2:   # enumerate(x): (index, element)
                self._bind(elts[1], p, env)
            else:
                for t in elts:
                    self._bind(t, U, env)

    def _iter_elem(self, itr, env):
        """(element path, is_enumerate)"""
        if isinstance(itr, ast.Call) and isinstance(itr.func, ast.Name) and itr.func.id == "enumerate" and itr.args:
            p = self.path(itr.args[0], env)
            return (None if p is None else (self.UNKNOWN if p == self.UNKNOWN else p + "[]")), True
        p = self.path(itr, env)
        if p is None:
            return None, False
        if isinstance(itr, ast.Call) and isinstance(itr.func, ast.Attribute) and itr.func.attr in ("items", "values", "keys"):
            return self.UNKNOWN, False
        return (self.UNKNOWN if p == self.UNKNOWN else p + "[]"), False

    def _analyze(self, fn, final):
        env = dict(self.param_paths[id(fn)])
        nodes = list(ast.walk(fn))
        for _ in range(6):
            n0 = len(env)
            for n in nodes:
                if isinstance(n, ast.Assign):
                    p = self.path(n.value, env)
                    for t in n.targets:
                        self._bind(t, p, env)
                elif isinstance(n, ast.AnnAssign) and n.value is not None:
                    self._bind(n.target, self.path(n.value, env), env)
                elif isinstance(n, ast.NamedExpr):
                    self._bind(n.target, self.path(n.value, env), env)
                elif isinstance(n, (ast.For, ast.comprehension)):
                    p, enum = self._iter_elem(n.iter, env)
                    self._bind(n.target, p, env, it=enum or None)
                elif isinstance(n, ast.Return) and n.value is not None:
                    p = self.path(n.value, env)
                    if p is not None and fn.name not in self.ret:
                        self.ret[fn.name] = p
            if len(env) == n0:
                break
        for n in nodes:
            if isinstance(n, ast.Call):
                self._propagate_call(n, env)
        if not final:
            return
        for n in nodes:
            self._collect(n, env)

    def _propagate_call(self, call, env):
        f = call.func
        name = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else None)
        if name not in self.funcs:
            return
        for fn in self.funcs[name]:
            params = [a.arg for a in fn.args.args]
            off = 1 if params and params[0] in ("self", "cls") and isinstance(f, ast.Attribute) else 0
            tgt = self.param_paths.setdefault(id(fn), {})
            for i, a in enumerate(call.args):
                p = self.path(a, env)
                if p is not None and i + off < len(params):
                    tgt.setdefault(params[i + off], p)
            for kw in call.keywords:
                p = self.path(kw.value, env)
                if p is not None and kw.arg in params:
                    tgt.setdefault(kw.arg, p)

    def _collect(self, n, env):
        U = self.UNKNOWN
        ln = getattr(n, "lineno", 0)
        if isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Load):
            base = self.path(n.value, env)
            if base is not None:
                k = self.const_str(n.slice)
                if k is not None:
                    self.reads.append((ln, base, k, "[]"))
                elif not isinstance(n.slice, (ast.Constant, ast.Slice)) or isinstance(getattr(n.slice, "value", None), str):
                    if base != U and not self._is_list_path(base):
                        self.unresolved.append((ln, f"dynamic key on message part '{base or 'root'}'"))
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            base = self.path(n.func.value, env)
            if base is not None:
                if n.func.attr in ("get", "pop", "setdefault") and n.args:
                    k = self.const_str(n.args[0])
                    if k is not None:
                        self.reads.append((ln, base, k, "." + n.func.attr))
                    else:
                        self.unresolved.append((ln, f"dynamic key in .{n.func.attr}() on '{base or 'root'}'"))
                elif n.func.attr in ("items", "values", "keys"):
                    self.unresolved.append((ln, f"iterates all of '{base or 'root'}' via .{n.func.attr}()"))
        elif isinstance(n, ast.Compare):
            if len(n.ops) >= 1:
                left, right = n.left, n.comparators[0]
                if isinstance(n.ops[0], (ast.In, ast.NotIn)):
                    k = self.const_str(left)
                    base = self.path(right, env)
                    if k is not None and base is not None and (base == _Taint.UNKNOWN or base in self.obj_paths):
                        self.reads.append((ln, base, k, "in"))
                # message-type comparison
                sides = [n.left] + list(n.comparators)
                is_type = [self.path(s, env) == "type" for s in sides]
                if any(is_type):
                    vals = []
                    for s, t in zip(sides, is_type):
                        if t:
                            continue
                        v = self.const_str(s)
                        if v is not None:
                            vals.append(v)
                        elif isinstance(s, (ast.Tuple, ast.List, ast.Set)):
                            vals += [x for x in (self.const_str(e) for e in s.elts) if x is not None]
                    self.type_compares.append((ln, vals))
        elif isinstance(n, ast.Call) and (
                (isinstance(n.func, ast.Name) and n.func.id in ("dict", "vars"))
                or (isinstance(n.func, ast.Attribute) and n.func.attr in ("dumps", "deepcopy", "copy") and isinstance(n.func.value, ast.Name) and n.func.value.id in ("json", "copy", "pickle"))):
            for a in n.args:
                if self.path(a, env) is not None:
                    self.unresolved.append((ln, "whole message part copied/serialised: all keys touched"))
        elif isinstance(n, ast.Dict):
            for k, v in zip(n.keys, n.values):
                if k is None and self.path(v, env) is not None:
                    self.unresolved.append((ln, "**message part spread: all keys touched"))

    @staticmethod
    def _is_list_path(p):
        return not p.endswith("]") and p.split(".")[-1] in (
            "players", "action_log", "match_action_log", "community_cards", "your_cards")


def _f(level, kind, line, msg):
    return {"level": level, "kind": kind, "line": line, "message": msg}


def check_bot_static(path):
    """Static contract check. Returns a dict; result['ok'] is False if any finding has level 'error'."""
    path = str(path)
    src = Path(path).read_text()
    out = {"path": path, "ok": True, "findings": [], "keys_read": [], "types_compared": [],
           "unresolved": [], "validator_static": [], "limitations": __doc__.split("LIMITS OF THE STATIC CHECK")[1].split('"""')[0].strip()}
    fnd = out["findings"]
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        fnd.append(_f("error", "syntax", e.lineno, str(e)))
        out["ok"] = False
        return out
    schema = load_schema("2026")
    allowed = schema_paths(schema) | schema_paths(load_schema("2027"))   # union: each engine's keys are legal somewhere
    only27 = only_2027_paths()
    leaves = _leaf_names(allowed)

    decide = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "decide"), None)
    if decide is None:
        fnd.append(_f("error", "no_decide", None, "no top-level decide()"))
    else:
        obj = {p for sc in (schema, load_schema("2027")) for mt in ALLOWED_TYPES for p, e in sc['message_types'].get(mt, {'keys': {}})['keys'].items() if e['types'] == ['object']}
        t = _Taint(tree, obj)
        t.run(decide)
        seen = set()
        for ln, parent, key, how in sorted(t.reads):
            if parent == _Taint.UNKNOWN:
                full = None
                ok = key in leaves
            else:
                full = _join(parent, key)
                ok = full in allowed
            out["keys_read"].append({"line": ln, "path": full or f"?.{key}", "via": how, "in_schema": ok})
            if ok and full in only27 and how == "[]":
                fnd.append(_f("error", "engine_2027_key_without_fallback", ln,
                              f"reads 2027-only key '{full}' by subscript: raises KeyError on the 2026 engine (use .get with a default)"))
            if not ok and (ln, full or key) not in seen:
                seen.add((ln, full or key))
                fnd.append(_f("error", "key_not_in_schema", ln,
                              f"reads key '{full or key}' via {how} which the real sandbox never sends"
                              + (" (path unresolved, leaf name not in schema)" if full is None else "")))
        for ln, vals in sorted(t.type_compares):
            out["types_compared"].append({"line": ln, "values": vals})
            for v in vals:
                if v not in ALLOWED_TYPES:
                    fnd.append(_f("error", "message_type_not_sent", ln,
                                  f"compares message type against '{v}': the real sandbox never sends "
                                  f"'{v}' (only action_request and warmup; sandbox/match.py:290)"))
        for ln, msg in sorted(set(t.unresolved)):
            out["unresolved"].append({"line": ln, "message": msg})
            fnd.append(_f("warn", "unresolved_read", ln, msg + " (static analysis cannot tell which keys)"))

    # literals that look like non-contract message types, wherever they appear
    suspicious = {"hand_complete", "hand_start", "hand_result", "hand_end", "showdown_result", "match_complete", "game_over"}
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value in suspicious:
            if not any(f["line"] == n.lineno and f["kind"] == "message_type_not_sent" for f in fnd):
                fnd.append(_f("error", "suspicious_message_literal", n.lineno,
                              f"string literal '{n.value}' (a message type the real sandbox never sends)"))

    # output, file writes, banned constructs
    try:
        V = _load_validator_module()
        forbidden = set(V.FORBIDDEN_MODULES)
        out["validator_static"] = V.check_static(path)
    except Exception as e:  # pragma: no cover
        forbidden = set()
        fnd.append(_f("warn", "validator_import", None, f"could not import official validator: {e}"))
    for v in out["validator_static"]:
        if v["level"] == "error":
            fnd.append(_f("error", "validator_static", None, f"official validator static check: {v['message']}"))

    def chain(node):
        parts = []
        while isinstance(node, ast.Attribute):
            parts.append(node.attr)
            node = node.value
        if isinstance(node, ast.Name):
            parts.append(node.id)
            return ".".join(reversed(parts))
        return ""

    for n in ast.walk(tree):
        ln = getattr(n, "lineno", None)
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            names = [a.name.split(".")[0] for a in n.names] if isinstance(n, ast.Import) else \
                ([n.module.split(".")[0]] if n.module else [])
            for nm in names:
                if nm in forbidden:
                    fnd.append(_f("error", "forbidden_import", ln, f"imports banned module '{nm}' (official validator FORBIDDEN_MODULES)"))
                if nm == "logging":
                    fnd.append(_f("warn", "stderr_logging", ln, "imports logging (default handler writes to stderr; match.py never reads stderr, a full pipe can block the bot)"))
                if nm in ("tempfile", "shutil", "sqlite3"):
                    fnd.append(_f("warn", "filesystem_module", ln, f"imports '{nm}' (writes are not allowed in the sandbox)"))
        if isinstance(n, ast.Call):
            c = chain(n.func) if isinstance(n.func, ast.Attribute) else (n.func.id if isinstance(n.func, ast.Name) else "")
            if c in ("eval", "exec", "compile", "__import__"):
                fnd.append(_f("error", "banned_construct", ln, f"calls {c}() (banned by the official validator)"))
            if c == "print":
                fileKw = next((k.value for k in n.keywords if k.arg == "file"), None)
                if fileKw_is(fileKw=fileKw, name="sys.stderr"):
                    fnd.append(_f("error", "stderr_write", ln, "print(file=sys.stderr)"))
                elif fileKw is None or fileKw_is(fileKw, "sys.stdout"):
                    fnd.append(_f("error", "stdout_write", ln, "print() to stdout: stdout is the JSON protocol channel to the runner"))
            if c in ("sys.stdout.write", "sys.stdout.writelines", "sys.stdout.flush", "sys.stdout.buffer.write"):
                fnd.append(_f("error", "stdout_write", ln, f"{c}(): stdout is the JSON protocol channel"))
            if c in ("sys.stderr.write", "sys.stderr.writelines", "sys.stderr.flush"):
                fnd.append(_f("error", "stderr_write", ln, f"{c}()"))
            if c.startswith("traceback.print") or c in ("traceback.print_exc", "warnings.warn") or c.startswith("logging."):
                fnd.append(_f("warn", "stderr_write", ln, f"{c}() writes to stderr"))
            if c == "open" or c.endswith(".open") and c.split(".")[0] in ("io", "codecs", "gzip", "bz2", "lzma", "os"):
                mode = None
                if len(n.args) >= 2:
                    mode = n.args[1]
                for k in n.keywords:
                    if k.arg == "mode":
                        mode = k.value
                if c == "os.open":
                    fnd.append(_f("warn", "file_open", ln, "os.open(): flags not statically checked"))
                elif mode is None:
                    pass   # read-only default
                elif isinstance(mode, ast.Constant) and isinstance(mode.value, str):
                    if any(ch in mode.value for ch in "wax+"):
                        fnd.append(_f("error", "file_write", ln, f"open(..., '{mode.value}') opens a file for writing"))
                else:
                    fnd.append(_f("warn", "file_open", ln, "open() with a mode that is not a constant: cannot tell if it writes"))
            if isinstance(n.func, ast.Attribute) and n.func.attr in ("write_text", "write_bytes", "touch", "mkdir", "unlink") :
                fnd.append(_f("error", "file_write", ln, f".{n.func.attr}() (file write or filesystem change)"))
            if isinstance(n.func, ast.Attribute) and n.func.attr in ("save", "savez", "savez_compressed", "savetxt", "to_csv") \
                    and chain(n.func).split(".")[0] in ("np", "numpy", "pd", "pandas"):
                fnd.append(_f("error", "file_write", ln, f"{chain(n.func)}() writes a file"))
        if isinstance(n, ast.Attribute) and chain(n) in ("sys.stdout", "sys.stderr") and not any(
                f["line"] == ln and f["kind"] in ("stdout_write", "stderr_write") for f in fnd):
            fnd.append(_f("warn", "std_stream_use", ln, f"uses {chain(n)}"))

    out["findings"] = sorted(fnd, key=lambda f: (f["line"] or 0, f["kind"]))
    out["ok"] = not any(f["level"] == "error" for f in fnd)
    return out


def fileKw_is(fileKw, name):
    if fileKw is None:
        return False
    parts = []
    node = fileKw
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
    return ".".join(reversed(parts)) == name


# --------------------------------------------------------------------------- dynamic

class _Rec:
    def __init__(self, bot_file):
        self.bot_file = os.path.abspath(bot_file)
        self.reads = {}          # (msg_kind, full_path) -> first line in bot file
        self.missing = {}        # (msg_kind, full_path) -> line: read by subscript/pop while the key was absent (KeyError)

    def where(self):
        f = sys._getframe(2)
        while f is not None:
            if os.path.abspath(f.f_code.co_filename) == self.bot_file:
                return f.f_lineno
            f = f.f_back
        return None

    def note(self, kind, path, line=None):
        self.reads.setdefault((kind, path), line if line is not None else self.where())


class SpyDict(dict):
    """dict that records every key the bot reads (by subscript, get, in, pop, iteration)."""
    def __init__(self, data, path, rec, kind):
        super().__init__({k: _wrap(v, _join(path, k), rec, kind) for k, v in data.items()})
        self._path, self._rec, self._kind = path, rec, kind

    def _n(self, k):
        self._rec.note(self._kind, _join(self._path, str(k)))

    def __getitem__(self, k):
        self._n(k)
        if not super().__contains__(k):
            self._rec.missing.setdefault((self._kind, _join(self._path, str(k))), self._rec.where())
        return super().__getitem__(k)

    def get(self, k, default=None):
        self._n(k)
        return super().get(k, default)

    def __contains__(self, k):
        self._n(k)
        return super().__contains__(k)

    def pop(self, k, *a):
        self._n(k)
        return super().pop(k, *a)

    def setdefault(self, k, d=None):
        self._n(k)
        return super().setdefault(k, d)

    def __iter__(self):
        self._rec.note(self._kind, _join(self._path, "<iterated: all keys>"))
        return super().__iter__()


class SpyList(list):
    def __init__(self, data, path, rec, kind):
        super().__init__([_wrap(v, path + "[]", rec, kind) for v in data])


def _wrap(v, path, rec, kind):
    if isinstance(v, dict):
        return SpyDict(v, path, rec, kind)
    if isinstance(v, list):
        return SpyList(v, path, rec, kind)
    return v


def load_sample_messages(engine="2026"):
    with gzip.open(SAMPLE_PATH_2027 if engine == "2027" else SAMPLE_PATH, "rt") as f:
        return [json.loads(l) for l in f]


def _hand_ids(msgs):
    seen = []
    for m in msgs:
        h = m.get("hand_id")
        if h is not None and h not in seen:
            seen.append(h)
    return seen


def make_hand_complete(last_req):
    """A non-contract message shaped like engine/game.py _build_result (+ the old harness's all_hole_cards)."""
    return {
        "type": "hand_complete", "hand_id": last_req["hand_id"], "street": last_req["street"],
        "pot": last_req["pot"], "community_cards": list(last_req["community_cards"]),
        "winners": [], "showdown": True,
        "revealed_cards": {p["bot_id"]: ["As", "Kd"] for p in last_req["players"] if not p["is_folded"]},
        "hand_strengths": {}, "action_log": list(last_req["action_log"]),
        "events": [{"type": "showdown", "street": last_req["street"], "pot": last_req["pot"],
                    "revealed_cards": {p["bot_id"]: ["As", "Kd"] for p in last_req["players"]}}],
        "final_stacks": {p["bot_id"]: p["stack"] for p in last_req["players"]},
        "all_hole_cards": {p["bot_id"]: ["As", "Kd"] for p in last_req["players"]},
    }


def build_sequences(msgs, hands):
    """(contract_only, with_extra): same real messages; the second has hand_complete after each hand."""
    ids = _hand_ids(msgs)[:hands]
    keep = [m for m in msgs if m.get("type") == "warmup" or m.get("hand_id") in ids]
    base, extra = [], []
    last = None
    for m in keep:
        if last is not None and m.get("hand_id") != last["hand_id"] and m.get("type") == "action_request":
            extra.append(make_hand_complete(last))
        base.append(m)
        extra.append(m)
        if m.get("type") == "action_request":
            last = m
    if last is not None:
        extra.append(make_hand_complete(last))
    return base, extra


def _load_module(path, tag):
    spec = importlib.util.spec_from_file_location(f"contract_bot_{tag}", path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path.pop(0)
    return mod


def _seed():
    random.seed(1234)
    try:
        import numpy as np
        np.random.seed(1234)
    except Exception:
        pass


def _run(path, seq, tag, wrap=True):
    """Run a fresh copy of the bot over seq. Returns decisions for contract messages, reads, output, exceptions."""
    rec = _Rec(path)
    out, err = io.StringIO(), io.StringIO()
    decisions, excs = [], []
    try:       # debug builds (tools/bundle.py --debug) put wall-clock counters under `_dbg_timing`; see below
        debug_build = "# flags: debug=True" in Path(path).read_text(encoding="utf-8", errors="replace")[:600]
    except Exception:
        debug_build = False
    env_old = dict(os.environ)
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        _seed()
        mod = _load_module(path, tag)
        for m in seq:
            kind = m.get("type", "<none>")
            arg = _wrap(copy.deepcopy(m), "", rec, kind) if wrap else copy.deepcopy(m)
            try:
                r = mod.decide(arg)
            except BaseException as e:   # noqa: BLE001  (a crash is a fold in the real runner)
                r = {"exception": type(e).__name__}
                excs.append((kind, type(e).__name__, str(e)[:120]))
            if kind in ALLOWED_TYPES:
                if debug_build and isinstance(r, dict) and "_dbg_timing" in r:
                    r = {k: v for k, v in r.items() if k != "_dbg_timing"}      # the ONLY key ignored, debug builds only
                decisions.append(json.dumps(r, sort_keys=True, default=str))
    os.environ.clear()
    os.environ.update(env_old)
    return {"decisions": decisions, "reads": rec.reads, "missing": rec.missing, "stdout": out.getvalue(), "stderr": err.getvalue(),
            "exceptions": excs}


def check_bot_dynamic(path, hands=60, engine="2026"):
    """Replay recorded real messages through key-recording proxies.

    Fails if (1) the bot reads a key outside the schema, (2) the bot reads anything but `type` from a message
    type the real sandbox never sends, (3) decisions differ with vs without injected hand_complete messages,
    (4) the bot writes to stdout during decide(). Uses the first `hands` hands of the recorded fixture.
    """
    path = str(path)
    out = {"path": path, "engine": engine, "ok": True, "findings": [], "hands": 0, "messages": 0, "keys_read": [], "exceptions": []}
    fnd = out["findings"]
    schema = load_schema(engine)
    allowed = schema_paths(schema)
    only27 = only_2027_paths() if engine == "2026" else set()    # absent on 2026: a guarded read (.get / in) is fine
    msgs = load_sample_messages(engine)
    base, extra = build_sequences(msgs, hands)
    out["hands"] = len(_hand_ids(base))
    out["messages"] = len(base)

    a1 = _run(path, base, "a1")
    a2 = _run(path, base, "a2")
    b = _run(path, extra, "b")

    # (1) keys outside the schema, on contract messages
    for (kind, p), line in sorted(a1["reads"].items(), key=lambda kv: (kv[1] or 0, kv[0])):
        if kind not in ALLOWED_TYPES:
            continue
        ok = p in allowed or p.endswith("<iterated: all keys>")
        out["keys_read"].append({"message": kind, "path": p, "line": line, "in_schema": ok})
        if p in only27 and (kind, p) in a1["missing"]:
            fnd.append(_f("error", "engine_2027_key_without_fallback", a1["missing"][(kind, p)],
                          f"reads 2027-only key '{p}' by subscript on the 2026 engine, where it is absent: KeyError, the decision is a fold"))
        elif p in only27:
            continue
        elif not ok:
            fnd.append(_f("error", "key_not_in_schema", line, f"at runtime read key '{p}' of a {kind} message; the real sandbox never sends it"))
    # (2) any read of a non-contract message beyond `type`
    nc = {}
    for src_run in (b,):
        for (kind, p), line in src_run["reads"].items():
            if kind in ALLOWED_TYPES:
                continue
            nc.setdefault(kind, {})[p] = line
    for kind, d in nc.items():
        # Stateless bots that blindly read their normal keys from a stray message just crash (harmless).
        # What matters: reading keys that exist only in the non-contract message.
        keys = sorted(k for k in d if k != "type" and k not in allowed)
        if keys:
            first = min((l for k, l in d.items() if k in keys and l), default=None)
            fnd.append(_f("error", "reads_non_contract_message", first,
                          f"bot reads {keys[:6]}{'...' if len(keys) > 6 else ''} from a '{kind}' message; "
                          f"the real sandbox never sends '{kind}', so this code never runs in the event"))
    # (3) decisions with vs without extra messages
    if a1["decisions"] != a2["decisions"]:
        n = sum(x != y for x, y in zip(a1["decisions"], a2["decisions"]))
        fnd.append(_f("error", "nondeterministic", None,
                      f"bot is not deterministic on identical input ({n} of {len(a1['decisions'])} decisions differ between two seeded runs); "
                      "cannot test independence from non-contract messages (time/unseeded RNG?)"))
    elif a1["decisions"] != b["decisions"]:
        idx = [i for i, (x, y) in enumerate(zip(a1["decisions"], b["decisions"])) if x != y]
        fnd.append(_f("error", "decisions_depend_on_non_contract_messages", None,
                      f"{len(idx)} of {len(a1['decisions'])} decisions change when hand_complete messages are also delivered "
                      f"(first at decision #{idx[0]}: {a1['decisions'][idx[0]]} vs {b['decisions'][idx[0]]})"))
    # (4) output
    if a1["stdout"]:
        fnd.append(_f("error", "stdout_write", None, f"wrote {len(a1['stdout'])} chars to stdout during decide(): corrupts the JSON protocol"))
    if a1["stderr"]:
        fnd.append(_f("warn", "stderr_write", None, f"wrote {len(a1['stderr'])} chars to stderr"))
    out["exceptions"] = a1["exceptions"][:5]
    if a1["exceptions"] and len(a1["exceptions"]) > 0.2 * max(1, out["messages"]):
        fnd.append(_f("warn", "many_exceptions", None, f"{len(a1['exceptions'])} exceptions on real messages, e.g. {a1['exceptions'][0]}"))
    out["ok"] = not any(f["level"] == "error" for f in fnd)
    return out


# --------------------------------------------------------------------------- validator + combined

def run_validator(path):
    p = subprocess.run([sys.executable, str(VALIDATOR), str(path), "--json"], capture_output=True, text=True, timeout=300)
    try:
        r = json.loads(p.stdout)
        return {"passed": bool(r["passed"]), "errors": r.get("errors", []), "warnings": r.get("warnings", [])}
    except Exception:
        return {"passed": False, "errors": [f"validator produced no JSON (rc={p.returncode}): {p.stdout[-200:]} {p.stderr[-200:]}"], "warnings": []}


def check_bot(path, hands=60):
    """Accepted only if it passes on BOTH engines (2026 `dynamic`, 2027 `dynamic_2027`)."""
    s = check_bot_static(path)
    d = check_bot_dynamic(path, hands, "2026")
    d27 = check_bot_dynamic(path, hands, "2027")
    v = run_validator(path)
    return {"path": str(path), "ok": s["ok"] and d["ok"] and d27["ok"], "static": s, "dynamic": d, "dynamic_2027": d27, "validator": v}


def format_report(r):
    L = [f"CONTRACT CHECK {r['path']}: {'PASS' if r['ok'] else 'FAIL'}"]
    for name in ("static", "dynamic", "dynamic_2027"):
        x = r[name]
        L.append(f"  [{name}] {'pass' if x['ok'] else 'FAIL'}")
        for f in x["findings"]:
            L.append(f"    {f['level'].upper():5} {f['kind']}" + (f" line {f['line']}" if f["line"] else "") + f": {f['message']}")
    v = r["validator"]
    L.append(f"  [official validator, informational] {'PASSED' if v['passed'] else 'FAILED'}" + ("" if v["passed"] else f": {v['errors'][:2]}"))
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("bot")
    c.add_argument("--hands", type=int, default=60)
    c.add_argument("--json", action="store_true")
    a = ap.parse_args()
    r = check_bot(a.bot, a.hands)
    print(json.dumps(r, indent=1, default=str) if a.json else format_report(r))
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
