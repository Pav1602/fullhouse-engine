"""Cluster bootstrap helpers: cluster = (scenario, seed) (the six seat rotations of one seed share lineup and decks)."""
import numpy as np
NOM = 2400            # nominal hands per cluster: 6 rotations x 400 (scorecard convention: unplayed hands after a bust count 0)
B = 2000
SC = ["develop_one_neutral", "develop_one_tight", "develop_one_loose", "develop_one_aggressive", "develop_mixed", "reference_bots"]
HOUSE = SC[:5]
SHORT = {"develop_one_neutral": "neutral", "develop_one_tight": "tight", "develop_one_loose": "loose",
         "develop_one_aggressive": "aggr", "develop_mixed": "mixed", "reference_bots": "ref"}

class Frame:
    """rows -> per-cluster sums for arbitrary keys."""
    def __init__(self, rows, scen_list=None):
        self.clusters = sorted({(r["scen"], r["seed"]) for r in rows})
        self.cidx = {c: i for i, c in enumerate(self.clusters)}
        self.rows = rows
        self.rng = np.random.default_rng(12345)

    def vec(self, keyfn, valfn, keys=None):
        """dict key -> vector over clusters of sum(valfn(row)) for rows with that key"""
        out = {}
        for r in self.rows:
            k = keyfn(r)
            if k is None:
                continue
            v = out.setdefault(k, np.zeros(len(self.clusters)))
            v[self.cidx[(r["scen"], r["seed"])]] += valfn(r)
        return out

    def sel(self, scens):
        return np.array([c[0] in scens for c in self.clusters])

    def boot_idx(self, mask, B=B):
        ids = np.flatnonzero(mask)
        return self.rng.choice(ids, size=(B, len(ids)))

def per100(v, mask, bb=100.0):
    """BB/100 nominal for cluster-sum vector v restricted to mask"""
    return v[mask].sum() / bb / (NOM * mask.sum()) * 100

def ci(v, idx, bb=100.0, scale=None):
    m = v[idx].sum(axis=1) / idx.shape[1] / bb / NOM * 100
    return np.percentile(m, [2.5, 97.5])

def fmt(x, lo=None, hi=None, d=1):
    if lo is None:
        return ("%." + str(d) + "f") % x
    return ("%." + str(d) + "f [%." + str(d) + "f, %." + str(d) + "f]") % (x, lo, hi)
