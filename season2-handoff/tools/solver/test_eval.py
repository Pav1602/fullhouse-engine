"""Check the C 7-card evaluator against eval7 on random hands (ordering of pairs of hands, and category)."""
import random, subprocess, sys, eval7
BIN = "tools/solver/pfsolve"
R = "23456789TJQKA"; S = "shdc"   # card i: rank i>>2, suit i&3
def name(i): return R[i >> 2] + S[i & 3]
def c_rank(cs): return int(subprocess.check_output([BIN, "rank7"] + [str(c) for c in cs]))
random.seed(7)
bad = 0; N = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
cat_seen = set()
for t in range(N):
    h = []
    for _ in range(2):
        # bias toward paired/suited boards to hit all categories
        if t % 3 == 0:
            base = random.sample(range(52), 7)
        elif t % 3 == 1:
            su = random.randrange(4); pool = [i for i in range(52) if i & 3 == su]; base = random.sample(pool, 5) + random.sample([i for i in range(52) if i not in pool][:0] or range(52), 0)
            rest = [i for i in range(52) if i not in base]; base += random.sample(rest, 2)
        else:
            r = random.sample(range(13), 3); base = []
            for rr in r[:2]: base += [rr * 4 + s for s in random.sample(range(4), random.choice([2, 3, 4]))]
            base = list(dict.fromkeys(base))[:7]
            rest = [i for i in range(52) if i not in base]; base += random.sample(rest, 7 - len(base))
        h.append(base[:7])
    a, b = h
    ea = eval7.evaluate([eval7.Card(name(i)) for i in a]); eb = eval7.evaluate([eval7.Card(name(i)) for i in b])
    ca, cb = c_rank(a), c_rank(b)
    cat_seen.add(eval7.handtype(ea)); cat_seen.add(eval7.handtype(eb))
    if (ea > eb) - (ea < eb) != (ca > cb) - (ca < cb):
        bad += 1; print("MISMATCH", a, b, ea, eb, ca, cb)
print("pairs", N, "mismatches", bad, "categories", sorted(cat_seen))
