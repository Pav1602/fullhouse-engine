"""ev_sp: structural prior for ev_reraise's fold-to-re-raise estimate. Build flag `ev_sp=on|off` (needs ev_reraise and --live-model).

Predictor SP of tools/oppmodel/structural_prior.py (docs/season2/notes/structural-prior-reraise.md), constants fitted there on real FIT data only:
    f_prior = clip(1 - (1 - f0[reg]) * exp(-(B1 * z_open + B2 * z_size)), 0.01, 0.99)
    z_open  = ln((raises + M) / (expected_raises + M))          first-in keys pf_first_b1..b4: raises seen, and the population's expected raises
                                                                over this opponent's own first-in chances
    z_size  = (sum of open-size bins + M * MU_SZ) / (opens + M) - MU_SZ                key sz_open
    f0[reg] = population fold-to-re-raise rate of the table-size regime (key pf_own_vs_rr1|reg)
Combination rule (the brief): prior mean = M_const + (f_prior - f0[reg]) clipped to [0.02, 0.98]: the predictor's shift from the population rate,
laid on top of ev_reraise's constant, so an opponent with population-average signals (z = 0) gets exactly the constant. The constant, the
shrinkage weight and everything else stay ev_reraise's. Counter `ev.sp_prior` (debug builds) counts the decisions that used it.
Reads the live model's per-opponent counts; None (constant used) when anything is missing.
"""
from s9.features import feature, _VALUE_CHECKS as _SP_VALUE_CHECKS

SP_M = 3.059842151900768
SP_B1 = 0.792947427479877
SP_B2 = -0.2470385999239944
_SP_FI = ("pf_first_b1", "pf_first_b2", "pf_first_b3", "pf_first_b4")
_SP_POP = {}


def _check_sp(value):
    if str(value) not in ("on", "off"):
        raise ValueError("ev_sp value must be on or off, got %r" % value)


_SP_VALUE_CHECKS["ev_sp"] = _check_sp


@feature("ev_sp")
def _ev_sp_marker(state, ctx, base, param):
    return None             # a modifier of ev_reraise, never acts by itself (registered so the build accepts the flag)


def _sp_pop(m, key):
    """Population outcome means of a key (the model's 'unknown' type prior, as LIVE.predict_pooled uses)."""
    v = _SP_POP.get(key)
    if v is None:
        i = m.kidx[key]
        K = int(m.nout[i])
        a = m.alpha[i, :K, m.names.index("unknown")]
        s = float(a.sum())
        v = tuple(float(x) / s for x in a)
        _SP_POP[key] = v
    return v


def sp_prior_mean(L, bot_id, key, m_const):
    """Prior mean for the opponent's fold-to-re-raise on `key` (a pf_own_vs_rr1|<regime> key); None -> use the constant."""
    try:
        if L is None or not L._ok() or str(key).split("|", 1)[0] != "pf_own_vs_rr1":
            return None
        m = L.model
        f0 = _sp_pop(m, key)[0]
        st = m.state.get(bot_id)
        raises = exp_r = 0.0
        sz = szn = 0.0
        if st:
            for k in _SP_FI:
                i = m.kidx[k]
                n = st["n"][i]
                tot = float(n[0] + n[1] + n[2])
                raises += float(n[2])
                exp_r += tot * _sp_pop(m, k)[2]
            i = m.kidx["sz_open"]
            for b in range(5):
                c = float(st["n"][i, b])
                sz += b * c
                szn += c
        mu = sum(b * p for b, p in enumerate(_sp_pop(m, "sz_open")))
        import math
        x = SP_B1 * math.log((raises + SP_M) / (exp_r + SP_M)) + SP_B2 * ((sz + SP_M * mu) / (szn + SP_M) - mu)
        f = min(max(1.0 - (1.0 - f0) * math.exp(-x), 0.01), 0.99)
        return min(max(m_const + (f - f0), 0.02), 0.98)
    except Exception:
        return None
