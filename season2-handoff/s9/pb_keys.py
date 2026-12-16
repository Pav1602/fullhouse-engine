"""Situation keys of the postflop rules (ev_stab, ev_cbet; s9/ev_postflop.py): one opponent's answer (fold / call / raise) to the first bet of a street, heads-up, whoever made the bet.
s9/obs.py records them for every bettor (hero included) from the hands the live model consumes; this module only adds them to the model's spec, as prediction-only (aux) keys with a flat prior,
so the type likelihood and every other prediction stay exactly as they were. Bundled only with the flags (live.py imports it inside try/except ImportError).
Key = "pb_<spot>|hu";  spot = cbet (flop; the bettor made the last raise before the flop) or stab (turn after a checked-through flop, or river after a checked-through turn). One key per rule: the street and
who acts first only choose the population rate the count is shrunk toward (s9/ev_postflop_tables.py), they do not split the count."""
PB_SPOTS = ("cbet", "stab")
PB_KEYS = tuple("pb_%s|hu" % s for s in PB_SPOTS)


def pb_spot_key(spot):
    return "pb_%s|hu" % spot


def pb_extend_spec(spec):
    """Spec with the two keys added (aux, 3 outcomes, alpha [1, 1, 1] in every type). Returns a new dict; a spec that has them already is returned unchanged."""
    if all(k in spec["keys"] for k in PB_KEYS):
        return spec
    out = dict(spec)
    out["keys"] = list(spec["keys"]) + [k for k in PB_KEYS if k not in spec["keys"]]
    out["nout"] = dict(spec["nout"], **{k: 3 for k in PB_KEYS})
    out["aux"] = list(spec.get("aux", [])) + [k for k in PB_KEYS if k not in spec.get("aux", [])]
    out["types"] = [dict(t, alpha=dict(t["alpha"], **{k: [1.0, 1.0, 1.0] for k in PB_KEYS})) for t in spec["types"]]
    return out
