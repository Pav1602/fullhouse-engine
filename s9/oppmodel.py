"""Opponent model: mixture of types with Dirichlet-multinomial counts. Standard library + numpy only.

spec (dict, see tools/oppmodel/fit_types.py):
  keys   [str, ...]                     situation keys (model keys from s9.obs.model_key)
  nout   {key: n_outcomes}              outcome count per key (<= KMAX)
  aux    [key, ...]                     keys used for prediction only (not in the type likelihood)
  types  [{name, prior, alpha: {key: [a_0..a_{K-1}]}}]   Dirichlet pseudo-counts per type and key

Per opponent o: counts n[o][s][k]. Type weights  w[o][t] ~ prior_o[t] * prod_s DM(n[o][s] | alpha[t][s]) ** temper.
Prediction for (o, s): sum_t w[o][t] * (n + alpha[t][s]) / (N + sum alpha[t][s]).
Table pooling: prior_o = base prior + kappa * sum of the other seats' (unpooled) weights, then normalised.
kappa=0 switches pooling off. forget<1 decays counts and log-likelihood each hand of that opponent.
Dead seat: >= dead_after folds with nothing owed and at least half of free-check chances folded -> fold prob 0.97.
Kin pooling (option, kin_pi0 > 0; off by default): for each pair of opponents at the table keep the running log Bayes factor
"same strategy" vs "independently drawn strategies" summed over the (non-aux) keys, each key's Dirichlet-multinomial
probability of the pooled counts over the product of the separate ones, both under the population prior (spec["pop"] mean x c,
else the prior-weighted mean type alpha). w_ij = sigmoid(logit(kin_pi0) + log BF_ij). Prediction for i uses its counts plus
sum_j w_ij x counts of j; with every w = 0 it is exactly the shrinkage prediction. One dial: kin_pi0.
Never raises: any failure returns the uniform / prior answer.
"""
from __future__ import annotations

import math

import numpy as np

KMAX = 6
DEAD_FOLD = 0.97
KIN_X = 2048          # count table length for the kin log-probabilities (counts above are clamped)
KIN_N = 8192


class OppModel:
    def __init__(self, spec, kappa=0.0, forget=1.0, temper=1.0, dead_after=3, dead=True, kin_pi0=0.0, kin_temper=1.0):
        self.kappa = float(kappa)
        self.forget = float(forget)
        self.temper = float(temper)
        self.dead_after = int(dead_after)
        self.dead_on = bool(dead)
        self.keys = list(spec["keys"])
        self.kidx = {k: i for i, k in enumerate(self.keys)}
        S, T = len(self.keys), len(spec["types"])
        self.S, self.T = S, T
        self.nout = np.array([int(spec["nout"][k]) for k in self.keys])
        self.aux = np.array([k in set(spec.get("aux", [])) for k in self.keys])
        self.mask = np.zeros((S, KMAX), bool)
        for i, n in enumerate(self.nout):
            self.mask[i, :n] = True
        # alpha laid out (S, K, T) so a slice over types is contiguous; padded categories = 1 (cancel in ratios)
        self.alpha = np.ones((S, KMAX, T))
        self.names = []
        prior = np.zeros(T)
        for t, ty in enumerate(spec["types"]):
            self.names.append(ty["name"])
            prior[t] = ty["prior"]
            for i, k in enumerate(self.keys):
                a = np.asarray(ty["alpha"][k], float)
                self.alpha[i, :len(a), t] = np.maximum(a, 1e-6)
        self.prior = prior / prior.sum()
        self.logprior = np.log(self.prior)
        self.A = (self.alpha * self.mask[:, :, None]).sum(1)          # (S, T)
        self.state = {}
        self.table = []
        self._w = {}
        self._dirty = True
        self.kin_pi0 = float(kin_pi0) if kin_pi0 and 0.0 < float(kin_pi0) < 1.0 else 0.0
        self.kin_on = self.kin_pi0 > 0.0
        self.kin_temper = float(kin_temper)       # 1.0 = exact Bayes factor; <1 softens it (not used by default)
        if self.kin_on:
            self._kin_init(spec)

    # ---- kin pooling
    def _kin_init(self, spec):
        S = self.S
        a = np.ones((S, KMAX))
        pop = spec.get("pop")
        for i, k in enumerate(self.keys):
            K = int(self.nout[i])
            if pop and k in pop:
                a[i, :K] = np.maximum(np.asarray(pop[k]["mean"], float) * float(pop[k]["c"]), 1e-6)
            else:
                a[i, :K] = (self.alpha[i, :K] * self.prior[None, :]).sum(1)
        self._ka = a
        lg = np.log(a[:, :, None] + np.arange(KIN_X - 1)[None, None, :])
        self._LG = np.concatenate([np.zeros((S, KMAX, 1)), np.cumsum(lg, 2)], 2)           # (S, K, X)
        A = (a * self.mask).sum(1)
        self._LA = np.concatenate([np.zeros((S, 1)), np.cumsum(np.log(A[:, None] + np.arange(KIN_N - 1)[None, :]), 1)], 1)
        self._use = np.array([i for i in range(S) if not self.aux[i]])
        self._logit0 = math.log(self.kin_pi0 / (1.0 - self.kin_pi0))
        self._kterm = {}                  # (a, b) sorted -> per-key log BF terms (S,)
        self._ksum = {}
        self._kD = {}                     # bot -> per-key log DM of its own counts (S,)
        self._kdirty = {}                 # bot -> set of key indices changed since the last refresh
        self._kstale = True
        self._neff = {}

    def _kin_ldm(self, s_idx, x):
        """log DM(x | pop prior) up to constants that cancel in the Bayes factor. s_idx (m,), x (..., m, K) counts."""
        xi = np.clip(np.rint(x).astype(np.int64), 0, KIN_X - 1)
        kk = np.arange(KMAX)
        tot = self._LG[s_idx[..., None], kk, xi].sum(-1)
        N = np.clip(xi.sum(-1), 0, KIN_N - 1)
        return tot - self._LA[s_idx, N]

    def _kin_D(self, bot):
        d = self._kD.get(bot)
        if d is None:
            d = np.zeros(self.S)
            d[self._use] = self._kin_ldm(self._use, self._st(bot)["n"][self._use])
            self._kD[bot] = d
        return d

    def _kin_refresh(self):
        tab = list(self.table)
        # 1. single-bot terms for changed (bot, key)
        for i, ks in self._kdirty.items():
            if i in self._kD:
                sidx = np.array(sorted(ks), dtype=np.int64)
                self._kD[i][sidx] = self._kin_ldm(sidx, self._st(i)["n"][sidx])
        for b in tab:
            self._kin_D(b)
        # 2. pairs never evaluated: full evaluation
        for a_ in range(len(tab)):
            for b_ in range(a_ + 1, len(tab)):
                i, j = tab[a_], tab[b_]
                key = (i, j) if str(i) <= str(j) else (j, i)
                if key not in self._kterm:
                    t = np.zeros(self.S)
                    u = self._use
                    t[u] = self._kin_ldm(u, self._st(i)["n"][u] + self._st(j)["n"][u]) - self._kD[i][u] - self._kD[j][u]
                    self._kterm[key] = t
                    self._ksum[key] = float(t.sum())
        # 3. pairs with a changed key: one batched evaluation of the pooled counts
        trip = []
        for i, ks in self._kdirty.items():
            if i not in self._kD or i not in tab:
                continue
            for j in tab:
                if j != i:
                    for s in ks:
                        trip.append((i, j, s))
        P = len(tab)
        Nn = np.stack([self._st(b)["n"] for b in tab]) if P else None      # (P, S, K)
        if trip:
            row = {b: r for r, b in enumerate(tab)}
            ii = np.array([row[i] for i, _, _ in trip])
            jj = np.array([row[j] for _, j, _ in trip])
            sidx = np.array([s_ for _, _, s_ in trip], dtype=np.int64)
            ld = self._kin_ldm(sidx, Nn[ii, sidx] + Nn[jj, sidx])
            for (i, j, s_), v in zip(trip, ld.tolist()):
                key = (i, j) if str(i) <= str(j) else (j, i)
                t = self._kterm[key]
                new = v - self._kD[i][s_] - self._kD[j][s_]
                self._ksum[key] += new - t[s_]
                t[s_] = new
        self._kdirty = {}
        self._kstale = False
        W = np.zeros((P, P))
        for a_ in range(P):
            for b_ in range(a_ + 1, P):
                i, j = tab[a_], tab[b_]
                key = (i, j) if str(i) <= str(j) else (j, i)
                W[a_, b_] = W[b_, a_] = self._kin_sigmoid(self._ksum.get(key, 0.0))
        self._kW = W
        self._ktab = tab
        if P:
            eff = Nn + np.tensordot(W, Nn, axes=(1, 0))
            self._neff = {b: eff[a_] for a_, b in enumerate(tab)}
        else:
            self._neff = {}

    def _kin_sigmoid(self, lbf):
        x = max(-700.0, min(700.0, self._logit0 + self.kin_temper * lbf))
        return 1.0 / (1.0 + math.exp(-x))

    def kin_weight(self, a, b):
        """w_ab = P(a and b play the same strategy | table evidence); 0 when kin pooling is off or either is absent."""
        try:
            if not self.kin_on or a == b:
                return 0.0
            if self._kdirty or self._kstale:
                self._kin_refresh()
            if a not in self._ktab or b not in self._ktab:
                return 0.0
            return float(self._kW[self._ktab.index(a), self._ktab.index(b)])
        except Exception:
            return 0.0

    def kin_log_bf(self, a, b):
        key = (a, b) if str(a) <= str(b) else (b, a)
        if self._kdirty or self._kstale:
            self._kin_refresh()
        return float(self._ksum.get(key, 0.0))

    # ---- state
    def _st(self, bot):
        s = self.state.get(bot)
        if s is None:
            s = {"n": np.zeros((self.S, KMAX)), "N": np.zeros(self.S), "L": np.zeros(self.T),
                 "hands": 0, "free_fold": 0, "free_chances": 0}
            self.state[bot] = s
        return s

    def hands_seen(self, bot):
        s = self.state.get(bot)
        return s["hands"] if s else 0

    def set_table(self, players):
        try:
            self.table = list(players)
        except Exception:
            self.table = []
        self._dirty = True
        if self.kin_on:
            self._kstale = True

    def observe(self, bot, key, outcome):
        try:
            i = self.kidx.get(key)
            if i is None or not isinstance(outcome, (int, np.integer)) or not (0 <= outcome < self.nout[i]):
                return
            st = self._st(bot)
            if key == "crash":
                st["free_chances"] += 1
                st["free_fold"] += int(outcome == 1)
            if self.kin_on and not self.aux[i]:
                self._kdirty.setdefault(bot, set()).add(i)
            if not self.aux[i]:
                st["L"] += np.log((st["n"][i, outcome] + self.alpha[i, outcome]) / (st["N"][i] + self.A[i]))
            st["n"][i, outcome] += 1
            st["N"][i] += 1
            self._dirty = True
        except Exception:
            pass

    def end_hand(self, players):
        """Call once per hand with the players dealt in: counts hands, applies forgetting, sets the table."""
        try:
            self.table = list(players)
            if self.kin_on:
                self._kstale = True
            for b in players:
                st = self._st(b)
                st["hands"] += 1
                if self.forget < 1.0:
                    st["n"] *= self.forget
                    st["N"] *= self.forget
                    st["L"] *= self.forget
            self._dirty = True
        except Exception:
            pass

    def update_hand(self, hand):
        """hand: abstract hand record (s9.obs). Observations first, then hand counter/table."""
        from s9.obs import observe_hand      # single-line absolute import: tools/bundle.py rewrites it
        try:
            for bot, key, o in observe_hand(hand):
                self.observe(bot, key, o)
            self.end_hand(hand["players"])
        except Exception:
            pass

    # ---- weights
    def _post(self, st):
        lw = self.logprior + self.temper * st["L"]
        lw = lw - lw.max()
        w = np.exp(lw)
        return w / w.sum()

    def _refresh(self):
        base = {b: self._post(self._st(b)) for b in self.table}
        tot = sum(base.values()) if base else None
        self._w = {}
        for b in self.table:
            if self.kappa > 0 and len(base) > 1:
                pr = self.prior + self.kappa * (tot - base[b])
                lw = np.log(pr / pr.sum()) + self.temper * self._st(b)["L"]
                lw = lw - lw.max()
                w = np.exp(lw)
                self._w[b] = w / w.sum()
            else:
                self._w[b] = base[b]
        self._dirty = False

    def weights(self, bot):
        """Posterior type weights of a seat (pooled if kappa>0 and the seat is at the table)."""
        try:
            if self._dirty:
                self._refresh()
            w = self._w.get(bot)
            if w is None:
                w = self._post(self._st(bot))
            return w
        except Exception:
            return self.prior

    def is_dead(self, bot):
        s = self.state.get(bot)
        return bool(self.dead_on and s and s["free_fold"] >= self.dead_after
                    and s["free_fold"] >= 0.5 * s["free_chances"])

    def predict(self, bot, key):
        """Probability vector over the key's outcomes (sums to one). Unknown key -> None."""
        try:
            i = self.kidx.get(key)
            if i is None:
                return None
            K = int(self.nout[i])
            st = self._st(bot)
            w = self.weights(bot)
            nrow = st["n"][i, :K]
            if self.kin_on:
                if self._kdirty or self._kstale:
                    self._kin_refresh()
                ne = self._neff.get(bot)
                if ne is not None:
                    nrow = ne[i, :K]
            post = (nrow[:, None] + self.alpha[i, :K]) / (nrow.sum() + self.A[i])[None, :]   # (K, T)
            p = post @ w
            if K == 3 and key.split("|")[0] != "pf_limped_bb" and self.is_dead(bot) and not key.startswith("crash"):
                p = np.array([DEAD_FOLD, (1 - DEAD_FOLD) / 2, (1 - DEAD_FOLD) / 2])
            p = np.clip(p, 1e-9, None)
            return p / p.sum()
        except Exception:
            try:
                i = self.kidx.get(key)
                K = int(self.nout[i]) if i is not None else 2
            except Exception:
                K = 2
            return np.full(K, 1.0 / K)

    def type_weights(self, bot):
        return dict(zip(self.names, self.weights(bot).tolist()))
