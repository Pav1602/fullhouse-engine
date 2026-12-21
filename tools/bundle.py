"""Build bots/skantbot9/bot.py as ONE file from the s9 package.

  .venv/bin/python tools/bundle.py [--debug] [--old-seeding] [--with-tracker] [--out PATH]

Modules are concatenated in dependency order (ties alphabetical). Intra-package
imports (single-line `from s9.<mod> import a [as b]`) are rewritten in place, keeping
indentation: to nothing/aliases when <mod> is bundled, to `raise ImportError` when it
is not (so `try: from s9.tracker import update ... except` falls back). All bundled
modules share one namespace; the build fails on a top-level name clash.

Flags (recorded in the header together with a sha256 of the body):
  --debug         counters.DEBUG = True and the debug attach() (adds `_dbg` to replies)
  --old-seeding   legacy_base.OLD_SEEDING = True (skantbot8's crc32(hand_id_seat) seeding)
  --flags a=v,b=w feature flags (s9/features.py); recorded in the header. Empty = every feature off
  --out PATH      a directory (writes PATH/bot.py) or a path ending in .py (default bots/skantbot9/bot.py)
  --name NAME     shorthand for --out bots/variants/NAME
  --live-model    live opponent model: bundles tracker, obs, oppmodel, live and the types file (s9data/types_v0.json,
                  embedded as the string TYPES_JSON) and turns on the `#@live` blocks of main.py. Default builds
                  are byte-identical to what they were before this option existed.
  --eqcal-table P with eq_cal=...: bundle the table module P instead of s9/eq_cal_tables.py (experiment builds)
  --eqcal2-table P with eq_cal=veto2: bundle P instead of s9/eq_cal2_tables.py (s9/eq_cal2.py is bundled only for veto2)
  eq_cal=both|bothq|veto_tip|veto_tipq|veto_plan bundles s9/eq_cal3.py and s9/eq_cal3_tables.py (veto_calls plus the call side)
  --with-tracker  include s9/tracker.py if present (default: left out; the anchor build is
                  the legacy base alone, and the tracker currently fails the contract check)
Output is deterministic: no timestamps, sorted traversal.
"""
import argparse
import ast
import hashlib
import re
import sys
from pathlib import Path

S2 = Path(__file__).resolve().parents[1]
PKG = S2 / "s9"
DEFAULT_OUT = S2 / "bots" / "skantbot9" / "bot.py"
CORE_MODULES = ("budget", "counters", "features", "legacy_base", "main", "rng")
LIVE_MODULES = ("live", "obs", "oppmodel", "tracker")        # added by --live-model (plus the synthetic typesdata)
TYPES_FILE = S2 / "s9data" / "types_v0.json"
MAX_BYTES = 5 * 1024 * 1024


class BundleError(Exception):
    pass


def _apply_markers(src, debug, name, live=False):
    """Keep `#@release` blocks in release builds, `#@debug` blocks in debug builds, `#@live` blocks in --live-model builds."""
    out, mode = [], None
    for line in src.split("\n"):
        t = line.strip()
        if t in ("#@release", "#@debug", "#@live"):
            if mode is not None:
                raise BundleError("%s: nested marker" % name)
            mode = t[2:]
            continue
        if t == "#@end":
            if mode is None:
                raise BundleError("%s: #@end without marker" % name)
            mode = None
            continue
        if mode is None or (mode == "live" and live) or (mode in ("release", "debug") and (mode == "debug") == debug):
            out.append(line)
    if mode is not None:
        raise BundleError("%s: unterminated marker" % name)
    return "\n".join(out)


def _replace_once(src, old, new, name):
    if src.count(old) != 1:
        raise BundleError("%s: expected exactly one %r" % (name, old))
    return src.replace(old, new)


def _s9_imports(tree, name):
    res = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name == "s9" or a.name.startswith("s9."):
                    raise BundleError("%s: use `from s9.<mod> import name`, not `import %s`" % (name, a.name))
        elif isinstance(n, ast.ImportFrom):
            if n.level:
                raise BundleError("%s: relative import not supported (line %d)" % (name, n.lineno))
            m = n.module or ""
            if m == "s9" or m.startswith("s9."):
                if m == "s9" or m.count(".") != 1:
                    raise BundleError("%s line %d: import from s9.<mod> only" % (name, n.lineno))
                if n.end_lineno != n.lineno:
                    raise BundleError("%s line %d: multi-line s9 import not supported" % (name, n.lineno))
                if any(a.name == "*" for a in n.names):
                    raise BundleError("%s line %d: star import not supported" % (name, n.lineno))
                res.append(n)
    return res


def _bindings(tree):
    """(defined names, stdlib-import-bound names) at module top level (also inside try/if)."""
    defs, imps = set(), set()

    def target(t):
        if isinstance(t, ast.Name):
            defs.add(t.id)
        elif isinstance(t, (ast.Tuple, ast.List)):
            for e in t.elts:
                target(e)

    def visit(body):
        for n in body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                defs.add(n.name)
            elif isinstance(n, ast.Assign):
                for t in n.targets:
                    target(t)
            elif isinstance(n, (ast.AnnAssign, ast.AugAssign)):
                target(n.target)
            elif isinstance(n, ast.Import):
                for a in n.names:
                    imps.add((a.asname or a.name).split(".")[0])
            elif isinstance(n, ast.ImportFrom):
                if not ((n.module or "") == "s9" or (n.module or "").startswith("s9.")):
                    for a in n.names:
                        imps.add(a.asname or a.name)
            elif isinstance(n, (ast.Try,)):
                visit(n.body); visit(n.orelse); visit(n.finalbody)
                for h in n.handlers:
                    visit(h.body)
            elif isinstance(n, (ast.If, ast.For, ast.While, ast.With)):
                visit(n.body); visit(getattr(n, "orelse", []))
    visit(tree.body)
    return defs, imps


def parse_flags(text):
    """"a=v,b=w" -> {"a": "v", "b": "w"}; values may not contain commas."""
    out = {}
    for item in [t for t in (text or "").split(",") if t.strip()]:
        k, sep, v = item.partition("=")
        k, v = k.strip(), v.strip()
        if not sep or not k.isidentifier() or not v:
            raise BundleError("bad flag %r (want name=value)" % item)
        out[k] = v
    return out


def _types_source():
    """Synthetic module `typesdata`: the types file as one compact JSON string."""
    import json
    text = json.dumps(json.loads(TYPES_FILE.read_text(encoding="utf-8")), separators=(",", ":"), sort_keys=True)
    return "TYPES_JSON = %r\n" % text


def build(debug=False, old_seeding=False, tracker=False, flags=None, live_model=False, eqcal_table=None, eqcal2_table=None):
    names = sorted(p.stem for p in PKG.glob("*.py") if p.stem != "__init__")
    keep = set(CORE_MODULES) | (set(LIVE_MODULES) if live_model else set())
    if flags:       # atlas probes (s9/probes_atlas.py) are bundled only when one of their flags is on
        sys.path.insert(0, str(S2))
        try:
            from s9 import probes_atlas as _pa
            if any(k in _pa.ATLAS_NAMES for k in flags):
                keep.add("probes_atlas")
        except ImportError:
            pass
        finally:
            sys.path.remove(str(S2))
    if flags and str(flags.get("trap_probe")) == "on":       # randomised trap probe (s9/trap.py, idea E56): bundled only with its flag; reads the live tracker
        if not live_model:
            raise BundleError("flag trap_probe needs --live-model")
        keep.add("trap")
    if flags and "audit" in flags:       # coin-flip audit (s9/audit.py, idea E57): debug builds with the live model only
        if not (live_model and debug):
            raise BundleError("flag audit needs --live-model and --debug")
        keep.add("audit")
    if flags and "e61" in flags:       # E61 probe (s9/e61.py): self-contained, registers its flag on import, bundled only with its flag
        keep.add("e61")
        sys.path.insert(0, str(S2))
        try:
            from s9 import e61 as _e61
        finally:
            sys.path.remove(str(S2))
    if flags and "fmt_from_game" in flags:       # blinds and seat positions from the game (s9/fmt.py): bundled only with its flag
        keep.add("fmt")
    if flags and "river_size" in flags:       # public river size (s9/river_size.py): self-contained, registers its flag on import, bundled only with its flag
        keep.add("river_size")
        sys.path.insert(0, str(S2))
        try:
            from s9 import river_size as _rs
        finally:
            sys.path.remove(str(S2))
    if flags and "pushfold" in flags:       # shove-or-fold tables (s9/pushfold.py): self-contained, registers its flag on import
        keep.add("pushfold")
        sys.path.insert(0, str(S2))
        try:
            from s9 import pushfold as _pf
        finally:
            sys.path.remove(str(S2))
    if flags and any(f in flags for f in ("ev_reraise", "ev_steal", "ev_sp", "ev_rr4", "ev_squeeze", "ev_rr4_sq", "ev_hold", "ev_stab", "ev_cbet", "ev_lvkeys", "ev_def3")):     # EV engine (s9/ev_engine.py, ev_steal.py, ev_sp.py): bundled only with its flags; needs the live model
        if not live_model:
            raise BundleError("flags ev_reraise, ev_steal, ev_sp, ev_rr4 and ev_squeeze need --live-model")
        if "ev_sp" in flags and "ev_reraise" not in flags:
            raise BundleError("flag ev_sp modifies ev_reraise: give both")
        keep |= {"ev_engine", "ev_tables", "ev_tables12", "keymap"}
        if "ev_steal" in flags:
            keep |= {"ev_steal", "ev_steal_tables"}
        if "ev_sp" in flags:
            keep.add("ev_sp")
        if "ev_rr4" in flags:
            keep |= {"ev_rr4", "ev_rr4_tables"}
        if "ev_squeeze" in flags:
            keep |= {"ev_squeeze", "ev_sq_tables"}
        if "ev_rr4_sq" in flags:
            if "ev_rr4" not in flags:
                raise BundleError("flag ev_rr4_sq needs ev_rr4 (its values and its record)")
            keep |= {"ev_rr4", "ev_rr4_tables", "ev_rr4sq"}
        if "ev_hold" in flags:
            keep |= {"ev_hold", "ev_hold_tables", "ev_hold_tables2"}
        if "ev_def3" in flags:
            keep |= {"ev_def3", "ev_hold", "ev_hold_tables", "ev_hold_tables2", "ev_rr4", "ev_rr4_tables", "ev_rr4_tables2"}
        if "ev_stab" in flags or "ev_cbet" in flags:      # postflop rules (s9/ev_postflop.py): their keys and population table come with them
            keep |= {"ev_postflop", "ev_postflop_tables", "pb_keys"}
        # formula corrections (docs/season2/notes/ev-formula-audit.md, section Corrections): each table and the lv_ keys come only with the flag value that reads them
        if str(flags.get("ev_reraise")) in ("v13", "v13p"):
            keep.add("ev_tables13")
        if str(flags.get("ev_steal")) == "v3":
            keep |= {"ev_steal_tables3", "lv_keys", "lv_pop"}
        if str(flags.get("ev_rr4", "")).endswith(":c"):
            keep.add("ev_rr4_tables2")
        if str(flags.get("ev_rr4_sq")) in ("v2", "v2m"):       # the squeeze keys and population figures come only with the values that read them
            keep |= {"sq_keys", "sq_pop"}
        if "ev_lvkeys" in flags:
            if str(flags.get("ev_lvkeys")) == "on" and str(flags.get("ev_reraise")) not in ("v13", "v13p"):
                raise BundleError("flag ev_lvkeys=on is read by ev_reraise=v13 or v13p only: give one of them")
            keep |= {"lv_keys", "lv_pop"}
        sys.path.insert(0, str(S2))
        try:
            from s9 import ev_engine as _ev          # registers the features so validate_flag knows them
            if "ev_steal" in flags:
                from s9 import ev_steal as _evs
            if "ev_sp" in flags:
                from s9 import ev_sp as _evsp
            if "ev_rr4" in flags:
                from s9 import ev_rr4 as _evr4
            if "ev_squeeze" in flags:
                from s9 import ev_squeeze as _evsq
            if "ev_rr4_sq" in flags:
                from s9 import ev_rr4sq as _evrq
            if "ev_hold" in flags:
                from s9 import ev_hold as _evhd
            if "ev_def3" in flags:
                from s9 import ev_def3 as _evd3
            if "ev_stab" in flags or "ev_cbet" in flags:
                from s9 import ev_postflop as _evpf
            if "ev_lvkeys" in flags:
                from s9 import lv_keys as _evlv
        finally:
            sys.path.remove(str(S2))
    if flags and "eq_cal" in flags:      # calibrated equity at stack-committing decisions (s9/eq_cal.py); its table comes with it
        if not live_model:
            raise BundleError("flag eq_cal needs --live-model")
        keep |= {"eq_cal", "eq_cal_tables"}
        sys.path.insert(0, str(S2))
        try:
            from s9 import eq_cal as _eqc
            if str(flags["eq_cal"]) == "veto2":     # s9/eq_cal2.py and its own table, only for this value (eq_cal.py is unchanged)
                keep |= {"eq_cal2", "eq_cal2_tables"}
                from s9 import eq_cal2 as _eqc2
            if str(flags["eq_cal"]) in ("both", "bothq", "veto_tip", "veto_tipq", "veto_plan"):   # s9/eq_cal3.py (veto_calls + the call side) and its own table, only for these values
                keep |= {"eq_cal3", "eq_cal3_tables"}
                from s9 import eq_cal3 as _eqc3
        finally:
            sys.path.remove(str(S2))
    elif eqcal_table:
        raise BundleError("--eqcal-table needs the eq_cal flag")
    if eqcal2_table and not (flags and str(flags.get("eq_cal")) == "veto2"):
        raise BundleError("--eqcal2-table needs eq_cal=veto2")
    if not tracker:        # default build = the core modules only; modules other workers are developing stay out
        names = [n for n in names if n in keep]
    elif live_model:
        names = [n for n in names if n in keep or n == "tracker"]
    if live_model:
        for req in LIVE_MODULES:
            if req not in names:
                raise BundleError("missing s9/%s.py" % req)
        names = sorted(names + ["typesdata"])
    for req in ("budget", "counters", "features", "legacy_base", "main", "rng"):
        if req not in names:
            raise BundleError("missing s9/%s.py" % req)

    if flags:
        sys.path.insert(0, str(S2))
        try:
            from s9 import features as _feat
            for k, v in flags.items():
                _feat.validate_flag(k, v)
        except ValueError as e:
            raise BundleError(str(e))
        finally:
            sys.path.remove(str(S2))

    src = {}
    for n in names:
        s = _types_source() if n == "typesdata" else (Path(eqcal_table) if (n == "eq_cal_tables" and eqcal_table) else Path(eqcal2_table) if (n == "eq_cal2_tables" and eqcal2_table) else PKG / (n + ".py")).read_text(encoding="utf-8")
        s = _apply_markers(s, debug, n, live_model)
        if live_model and n != "typesdata":
            # `from __future__` is only legal at the top of a file; the bundle is one file, so drop it
            # (annotations are then evaluated at definition time, which is harmless for these modules)
            s = re.sub(r"(?m)^from __future__ import annotations[ \t]*$", "", s)
        if n == "live" and live_model:
            s = _replace_once(s, "\nENABLED = False", "\nENABLED = True", n)
        if n == "counters" and debug:
            s = _replace_once(s, "\nDEBUG = False", "\nDEBUG = True", n)
        if n == "legacy_base" and old_seeding:
            s = _replace_once(s, "\nOLD_SEEDING = False", "\nOLD_SEEDING = True", n)
        if n == "features" and flags:
            s = _replace_once(s, "\nFLAGS = {}", "\nFLAGS = %r" % (dict(sorted(flags.items())),), n)
        src[n] = s

    trees = {n: ast.parse(src[n], filename=n) for n in names}
    deps, imports, binds = {}, {}, {}
    for n in names:
        imports[n] = _s9_imports(trees[n], n)
        deps[n] = sorted({i.module.split(".")[1] for i in imports[n]} & set(names))
        binds[n] = _bindings(trees[n])

    # all bindings visible to importers (including alias names created by rewrites)
    for n in names:
        for i in imports[n]:
            dep = i.module.split(".")[1]
            for a in i.names:
                if dep in names:
                    if a.name not in binds[dep][0] | binds[dep][1]:
                        raise BundleError("%s imports %s from s9.%s which does not define it" % (n, a.name, dep))
                    if a.asname and a.asname != a.name:
                        binds[n][0].add(a.asname)

    order, done = [], set()

    def visit(n, stack=()):
        if n in done:
            return
        if n in stack:
            raise BundleError("import cycle: " + " -> ".join(stack + (n,)))
        for d in deps[n]:
            visit(d, stack + (n,))
        done.add(n)
        order.append(n)
    for n in names:
        if n != "main":
            visit(n)
    visit("main")

    # name clashes in the shared namespace
    owner = {}
    for n in order:
        for d in binds[n][0]:
            if d in owner:
                raise BundleError("top-level name %r defined in both s9/%s.py and s9/%s.py" % (d, owner[d], n))
            owner[d] = n
    for n in order:
        for d in binds[n][1]:
            if d in owner and owner[d] != n:
                raise BundleError("name %r is an import in s9/%s.py but defined in s9/%s.py" % (d, n, owner[d]))

    parts = []
    for n in order:
        lines = src[n].split("\n")
        for node in sorted(imports[n], key=lambda x: -x.lineno):
            dep = node.module.split(".")[1]
            ind = " " * node.col_offset
            if dep in names:
                new = [ind + "%s = %s" % (a.asname, a.name) for a in node.names if a.asname and a.asname != a.name]
                new = new or [ind + "pass"]
            else:
                new = [ind + "raise ImportError(%r)" % ("s9.%s not bundled" % dep)]
            lines[node.lineno - 1:node.end_lineno] = new
        parts.append("# " + "-" * 30 + " s9/%s.py " % n + "-" * 30 + "\n" + "\n".join(lines).rstrip("\n") + "\n")
    body = "\n\n".join(parts)
    if not debug and "_dbg" in body:
        raise BundleError("release build contains the debug key")
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    live_hdr = "# live_model: True\n" if live_model else ""
    header = ("# skantbot9 bundle. Generated by tools/bundle.py from s9/*.py; do not edit.\n"
              "# content-sha256: %s\n"
              "# flags: debug=%s old_seeding=%s tracker=%s features=%s\n"
              + live_hdr +
              "# modules: %s\n\n") % (digest, debug, old_seeding, "tracker" in order,
                                  ",".join("%s=%s" % kv for kv in sorted((flags or {}).items())) or "none", ", ".join(order))
    out = header + body
    if len(out.encode("utf-8")) >= MAX_BYTES:
        raise BundleError("bundle is %d bytes, limit %d" % (len(out.encode("utf-8")), MAX_BYTES))
    compile(out, "bot.py", "exec")
    return out, digest


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--debug", action="store_true")
    ap.add_argument("--old-seeding", action="store_true")
    ap.add_argument("--with-tracker", action="store_true")
    ap.add_argument("--live-model", action="store_true")
    ap.add_argument("--flags", default="")
    ap.add_argument("--name", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--eqcal-table", default=None, help="a generated eq_cal table module used in place of s9/eq_cal_tables.py (experiment builds)")
    ap.add_argument("--eqcal2-table", default=None, help="with eq_cal=veto2: a generated veto2 table module used in place of s9/eq_cal2_tables.py")
    a = ap.parse_args(argv)
    try:
        flags = parse_flags(a.flags)
        text, digest = build(a.debug, a.old_seeding, a.with_tracker, flags, a.live_model, a.eqcal_table, a.eqcal2_table)
    except BundleError as e:
        print("bundle error: %s" % e, file=sys.stderr)
        return 1
    if a.name and a.out:
        print("bundle error: give --name or --out, not both", file=sys.stderr)
        return 1
    out = Path(a.out) if a.out else (S2 / "bots" / "variants" / a.name if a.name else DEFAULT_OUT)
    if out.suffix != ".py":
        out = out / "bot.py"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("%s  %d bytes  sha256 %s" % (out, len(text.encode()), digest[:16]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
