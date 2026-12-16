/* Offline shove-or-fold solver for n-player (2..6) equal-stack preflop NLHE, chip-EV.
 *
 *   pfsolve gen   N M SEED OUT.pool            deal pool: M random deals for N players (exact card removal)
 *   pfsolve solve POOL N S ITERS BATCH SEED OUT.strat [EVALPOOL] [THREADS]
 *   pfsolve eval  POOL N S STRAT                best-response gain of a strategy on a pool
 *   pfsolve hueq  TRIALS SEED OUT.eq            heads-up class-vs-class equity matrix (stratified Monte Carlo)
 *   pfsolve rank7 c1..c7                        evaluator self-test helper (cards 0..51, rank=c>>2, suit=c&3)
 *
 * Game: seats 0..N-1 act in order; N-2 = small blind (0.5), N-1 = big blind (1). Every stack is S big blinds
 * (blind included). In turn each seat but the BB shoves or folds while nobody has shoved; after a shove the later
 * seats call all-in or fold. All fold: BB wins the small blind. Information set of a seat = (hand class, history).
 * Payoffs are exact chip expectations at showdown over sampled deals (hole cards of all players and the board are
 * drawn without replacement, so card removal between players and board is exact in expectation).
 * Method: CFR+ on the sampled-deal game, linear averaging. Best-response gain is computed exactly in that game.
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <omp.h>

#define MAXN 6
#define NCLS 169
#define MAXID 80

/* ---------------------------------------------------------------- evaluator */
static inline int topbit(uint32_t m) { return 31 - __builtin_clz(m); }
static inline uint32_t top_k(uint32_t m, int k) {   /* the k highest ranks of mask m packed as nibbles, highest first */
    uint32_t out = 0;
    for (int i = 0; i < k; i++) {
        if (!m) { out <<= 4; continue; }
        int b = topbit(m); out = (out << 4) | (uint32_t)b; m &= ~(1u << b);
    }
    return out;
}
static inline int straight_high(uint32_t m) {
    for (int h = 12; h >= 4; h--) { uint32_t w = 0x1Fu << (h - 4); if ((m & w) == w) return h; }
    if ((m & 0xF) == 0xF && (m & (1u << 12))) return 3;
    return -1;
}
/* 7 cards -> 24-bit score, larger is better */
static uint32_t eval7(const int *c) {
    int sc[4] = {0, 0, 0, 0}; uint32_t sm[4] = {0, 0, 0, 0}; int rc[13] = {0};
    for (int i = 0; i < 7; i++) { int r = c[i] >> 2, s = c[i] & 3; rc[r]++; sc[s]++; sm[s] |= 1u << r; }
    for (int s = 0; s < 4; s++) if (sc[s] >= 5) {
        int sf = straight_high(sm[s]);
        if (sf >= 0) return (8u << 20) | ((uint32_t)sf << 16);
        return (5u << 20) | top_k(sm[s], 5);
    }
    uint32_t pm = 0, m4 = 0, m3 = 0, m2 = 0;
    for (int r = 0; r < 13; r++) {
        if (rc[r]) pm |= 1u << r;
        if (rc[r] == 4) m4 |= 1u << r; else if (rc[r] == 3) m3 |= 1u << r; else if (rc[r] == 2) m2 |= 1u << r;
    }
    if (m4) { int q = topbit(m4); uint32_t rest = pm & ~(1u << q); return (7u << 20) | ((uint32_t)q << 16) | ((uint32_t)topbit(rest) << 12); }
    if (m3 && (m3 & (m3 - 1) || m2)) {
        int t = topbit(m3); uint32_t others = (m3 & ~(1u << t)) | m2; int p = topbit(others);
        return (6u << 20) | ((uint32_t)t << 16) | ((uint32_t)p << 12);
    }
    int sh = straight_high(pm);
    if (sh >= 0) return (4u << 20) | ((uint32_t)sh << 16);
    if (m3) { int t = topbit(m3); return (3u << 20) | ((uint32_t)t << 16) | (top_k(pm & ~(1u << t), 2) << 8); }
    if (m2) {
        int p1 = topbit(m2); uint32_t r2 = m2 & ~(1u << p1);
        if (r2) { int p2 = topbit(r2); uint32_t rest = pm & ~(1u << p1) & ~(1u << p2); return (2u << 20) | ((uint32_t)p1 << 16) | ((uint32_t)p2 << 12) | ((uint32_t)topbit(rest) << 8); }
        return (1u << 20) | ((uint32_t)p1 << 16) | (top_k(pm & ~(1u << p1), 3) << 4);
    }
    return top_k(pm, 5);
}

/* ---------------------------------------------------------------- rng */
typedef struct { uint64_t s[2]; } rng_t;
static inline uint64_t rotl(uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }
static inline uint64_t rnext(rng_t *r) {
    uint64_t s0 = r->s[0], s1 = r->s[1], res = s0 + s1; s1 ^= s0;
    r->s[0] = rotl(s0, 24) ^ s1 ^ (s1 << 16); r->s[1] = rotl(s1, 37); return res;
}
static uint64_t splitmix(uint64_t *x) { uint64_t z = (*x += 0x9E3779B97F4A7C15ull); z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull; z = (z ^ (z >> 27)) * 0x94D049BB133111EBull; return z ^ (z >> 31); }
static void rseed(rng_t *r, uint64_t seed) { uint64_t x = seed; r->s[0] = splitmix(&x); r->s[1] = splitmix(&x); }
static inline uint32_t rbelow(rng_t *r, uint32_t n) { return (uint32_t)(((rnext(r) >> 32) * (uint64_t)n) >> 32); }

static int cls_of(int a, int b) {
    int ra = a >> 2, rb = b >> 2, sa = a & 3, sb = b & 3;
    int hi = ra > rb ? ra : rb, lo = ra > rb ? rb : ra;
    if (ra == rb) return hi * 13 + lo;
    if (sa == sb) return hi * 13 + lo;
    return lo * 13 + hi;
}

/* ---------------------------------------------------------------- pool */
typedef struct { int n; int64_t m; uint8_t *cl; uint8_t *wm; } pool_t;   /* cl[m*n], wm[m*(1<<n)] winner mask per participant subset */

static void winners_for_deal(int n, const uint32_t *rk, uint8_t *wm) {
    for (int P = 1; P < (1 << n); P++) {
        uint32_t best = 0; int w = 0;
        for (int i = 0; i < n; i++) if (P >> i & 1) {
            if (rk[i] > best) { best = rk[i]; w = 1 << i; }
            else if (rk[i] == best) w |= 1 << i;
        }
        wm[P] = (uint8_t)w;
    }
}

static void gen_pool(int n, int64_t m, uint64_t seed, const char *out) {
    uint8_t *cl = malloc((size_t)m * n), *wm = malloc((size_t)m << n);
    if (!cl || !wm) { fprintf(stderr, "alloc\n"); exit(1); }
    int nthr = omp_get_max_threads();
    #pragma omp parallel num_threads(nthr)
    {
        int tid = omp_get_thread_num(); rng_t r; rseed(&r, seed * 1315423911ull + (uint64_t)tid * 7919 + 17);
        #pragma omp for schedule(static)
        for (int64_t d = 0; d < m; d++) {
            /* deterministic per-deal stream so the pool does not depend on thread count */
            rng_t rd; rseed(&rd, seed ^ ((uint64_t)d * 0x9E3779B97F4A7C15ull + 12345)); (void)r;
            int deck[52]; for (int i = 0; i < 52; i++) deck[i] = i;
            int need = 5 + 2 * n;
            for (int i = 0; i < need; i++) { int j = i + (int)rbelow(&rd, 52 - i); int t = deck[i]; deck[i] = deck[j]; deck[j] = t; }
            uint32_t rk[MAXN];
            for (int p = 0; p < n; p++) {
                int c7[7] = {deck[0], deck[1], deck[2], deck[3], deck[4], deck[5 + 2 * p], deck[6 + 2 * p]};
                rk[p] = eval7(c7); cl[d * n + p] = (uint8_t)cls_of(deck[5 + 2 * p], deck[6 + 2 * p]);
            }
            winners_for_deal(n, rk, wm + ((size_t)d << n));
        }
    }
    FILE *f = fopen(out, "wb"); int32_t hdr[2] = {n, 0}; int64_t mm = m;
    fwrite(hdr, 4, 2, f); fwrite(&mm, 8, 1, f); fwrite(cl, 1, (size_t)m * n, f); fwrite(wm, 1, (size_t)m << n, f); fclose(f);
    free(cl); free(wm);
}

static pool_t load_pool(const char *path) {
    FILE *f = fopen(path, "rb"); if (!f) { fprintf(stderr, "cannot open %s\n", path); exit(1); }
    int32_t hdr[2]; int64_t m; pool_t p;
    if (fread(hdr, 4, 2, f) != 2 || fread(&m, 8, 1, f) != 1) exit(1);
    p.n = hdr[0]; p.m = m;
    p.cl = malloc((size_t)m * p.n); p.wm = malloc((size_t)m << p.n);
    if (fread(p.cl, 1, (size_t)m * p.n, f) != (size_t)m * p.n) exit(1);
    if (fread(p.wm, 1, (size_t)m << p.n, f) != (size_t)m << p.n) exit(1);
    fclose(f); return p;
}

/* ---------------------------------------------------------------- tree */
static int N, NID, OFF[MAXN][MAXN + 1], OWNER[MAXID];
static double STACK;

static void build_ids(int n) {
    N = n; int id = n - 1;
    for (int a = 0; a < n - 1; a++) OWNER[a] = a;
    for (int s = 0; s < n - 1; s++)
        for (int j = s + 1; j < n; j++) { OFF[s][j] = id; for (int k = 0; k < (1 << (j - s - 1)); k++) OWNER[id + k] = j; id += 1 << (j - s - 1); }
    NID = id;
}

typedef struct { const uint8_t *cl; const uint8_t *wm; const double *sig; double *A; } dctx_t;   /* sig[id*NCLS+c] = P(act=1) */

static void leaf(const dctx_t *d, int P, double *u) {
    int k = __builtin_popcount(P);
    int sb = N - 2, bb = N - 1;
    double dead = ((P >> sb & 1) ? 0.0 : 0.5) + ((P >> bb & 1) ? 0.0 : 1.0);
    double pot = k * STACK + dead;
    int W = d->wm[P], nw = __builtin_popcount(W);
    double win = pot / nw - STACK;
    for (int i = 0; i < N; i++) {
        if (P >> i & 1) u[i] = (W >> i & 1) ? win : -STACK;
        else u[i] = (i == sb) ? -0.5 : (i == bb ? -1.0 : 0.0);
    }
}

/* value vector (conditional on reaching this node) of the response subtree after shover s, responder j next, P = set in so far */
static void resp(const dctx_t *d, int s, int j, int P, double *r, double *out) {
    if (j == N) { leaf(d, P, out); return; }
    int rel = (P >> (s + 1)) & ((1 << (j - s - 1)) - 1);
    int id = OFF[s][j] + rel, c = d->cl[j];
    double p = d->sig[id * NCLS + c];
    double uc[MAXN], uf[MAXN];
    double rj = r[j];     /* == 1 */
    r[j] = p; resp(d, s, j + 1, P | (1 << j), r, uc);
    r[j] = 1 - p; resp(d, s, j + 1, P, r, uf);
    r[j] = rj;
    double pi = 1.0; for (int k = 0; k < N; k++) if (k != j) pi *= r[k];
    if (pi != 0.0) { double *a = d->A + ((size_t)id * NCLS + c) * 2; a[0] += pi * uf[j]; a[1] += pi * uc[j]; }
    for (int i = 0; i < N; i++) out[i] = p * uc[i] + (1 - p) * uf[i];
}

static void one_deal(const dctx_t *d, const uint8_t *cl, const uint8_t *wm) {
    dctx_t dd = *d; dd.cl = cl; dd.wm = wm;
    double pre[MAXN + 1]; pre[0] = 1;
    for (int a = 0; a < N - 1; a++) pre[a + 1] = pre[a] * (1 - d->sig[a * NCLS + cl[a]]);
    double ush[MAXN][MAXN];
    for (int s = 0; s < N - 1; s++) {
        double r[MAXN];
        for (int k = 0; k < N; k++) r[k] = 1.0;
        for (int a = 0; a < s; a++) r[a] = 1 - d->sig[a * NCLS + cl[a]];
        r[s] = d->sig[s * NCLS + cl[s]];
        resp(&dd, s, s + 1, 1 << s, r, ush[s]);
    }
    double uf[MAXN + 1][MAXN];
    for (int i = 0; i < N; i++) uf[N - 1][i] = 0;
    uf[N - 1][N - 2] = -0.5; uf[N - 1][N - 1] = 0.5;
    for (int s = N - 2; s >= 0; s--) {
        double o = d->sig[s * NCLS + cl[s]];
        for (int i = 0; i < N; i++) uf[s][i] = o * ush[s][i] + (1 - o) * uf[s + 1][i];
        double *a = d->A + ((size_t)s * NCLS + cl[s]) * 2;
        a[0] += pre[s] * uf[s + 1][s]; a[1] += pre[s] * ush[s][s];
    }
}

/* accumulate action values A over deals [start, start+cnt) (cyclic) */
static void pass(const pool_t *p, int64_t start, int64_t cnt, const double *sig, double *Atot, int nthr) {
    size_t asz = (size_t)NID * NCLS * 2;
    memset(Atot, 0, asz * sizeof(double));
    #pragma omp parallel num_threads(nthr)
    {
        double *A = calloc(asz, sizeof(double));
        dctx_t d = {NULL, NULL, sig, A};
        #pragma omp for schedule(static)
        for (int64_t k = 0; k < cnt; k++) {
            int64_t i = (start + k) % p->m;
            one_deal(&d, p->cl + i * p->n, p->wm + (i << p->n));
        }
        #pragma omp critical
        for (size_t x = 0; x < asz; x++) Atot[x] += A[x];
        free(A);
    }
    for (size_t x = 0; x < asz; x++) Atot[x] /= (double)cnt;
}

/* best-response gain per seat from action values A under strategy sig */
static void gains(const double *A, const double *sig, double *g) {
    for (int i = 0; i < N; i++) g[i] = 0;
    for (int id = 0; id < NID; id++) for (int c = 0; c < NCLS; c++) {
        const double *a = A + ((size_t)id * NCLS + c) * 2; double s = sig[id * NCLS + c];
        double base = (1 - s) * a[0] + s * a[1], best = a[0] > a[1] ? a[0] : a[1];
        g[OWNER[id]] += best - base;
    }
}
static void save_strat(const char *path, const double *sbar, double iters) {
    FILE *f = fopen(path, "wb"); int32_t hdr[3] = {N, NID, NCLS}; fwrite(hdr, 4, 3, f);
    float *buf = malloc(sizeof(float) * NID * NCLS);
    for (int x = 0; x < NID * NCLS; x++) buf[x] = (float)sbar[x];
    fwrite(buf, 4, (size_t)NID * NCLS, f); free(buf); (void)iters; fclose(f);
}
static void load_strat(const char *path, double *sig) {
    FILE *f = fopen(path, "rb"); int32_t hdr[3]; if (!f || fread(hdr, 4, 3, f) != 3) exit(1);
    float *buf = malloc(sizeof(float) * NID * NCLS);
    if (fread(buf, 4, (size_t)NID * NCLS, f) != (size_t)NID * NCLS) exit(1);
    for (int x = 0; x < NID * NCLS; x++) sig[x] = buf[x];
    free(buf); fclose(f);
}

static void report(const char *tag, const double *g, int iter) {
    double mx = 0; printf("%s iter %d gains:", tag, iter);
    for (int i = 0; i < N; i++) { printf(" %.5f", g[i]); if (g[i] > mx) mx = g[i]; }
    printf("  max %.5f\n", mx); fflush(stdout);
}

static void solve(const pool_t *tr, const pool_t *ev, int n, double S, int iters, int64_t batch, uint64_t seed, const char *out, int nthr) {
    build_ids(n); STACK = S;
    size_t ns = (size_t)NID * NCLS, asz = ns * 2;
    double *sig = malloc(ns * 8), *R = calloc(asz, 8), *A = malloc(asz * 8), *sbar = calloc(ns, 8), *g = malloc(8 * MAXN);
    for (size_t x = 0; x < ns; x++) sig[x] = 0.5;
    double wsum = 0; int64_t pos = 0; rng_t r; rseed(&r, seed); (void)r;
    if (batch <= 0 || batch > tr->m) batch = tr->m;
    double *savg = malloc(ns * 8);
    int ck = iters / 10 > 0 ? iters / 10 : 1; double best_gap = 1e9;
    for (int t = 1; t <= iters; t++) {
        pass(tr, pos, batch, sig, A, nthr); pos = (pos + batch) % tr->m;
        for (size_t x = 0; x < ns; x++) {
            double s = sig[x], *a = A + 2 * x, *rr = R + 2 * x, base = (1 - s) * a[0] + s * a[1];
            rr[0] += a[0] - base; if (rr[0] < 0) rr[0] = 0;
            rr[1] += a[1] - base; if (rr[1] < 0) rr[1] = 0;
            sbar[x] += (double)t * s;
        }
        wsum += t;
        for (size_t x = 0; x < ns; x++) { double *rr = R + 2 * x, tot = rr[0] + rr[1]; sig[x] = tot > 1e-15 ? rr[1] / tot : 0.5; }
        if (t % ck == 0 || t == iters) {
            for (size_t x = 0; x < ns; x++) savg[x] = sbar[x] / wsum;
            pass(ev ? ev : tr, 0, (ev ? ev : tr)->m, savg, A, nthr); gains(A, savg, g);
            double mx = 0; for (int i = 0; i < n; i++) if (g[i] > mx) mx = g[i];
            report(ev ? "avg(eval-pool)" : "avg(train)", g, t);
            if (mx < best_gap) { best_gap = mx; }
            save_strat(out, savg, wsum);
        }
    }
    for (size_t x = 0; x < ns; x++) savg[x] = sbar[x] / wsum;
    save_strat(out, savg, wsum);
    pass(tr, 0, tr->m, savg, A, nthr); gains(A, savg, g); report("FINAL train", g, iters);
    if (ev) { pass(ev, 0, ev->m, savg, A, nthr); gains(A, savg, g); report("FINAL holdout", g, iters); }
}

/* ---------------------------------------------------------------- heads-up equity matrix */
static void hueq(int trials, uint64_t seed, const char *out) {
    int combos[NCLS][12][2], nc[NCLS]; memset(nc, 0, sizeof nc);
    for (int a = 0; a < 52; a++) for (int b = a + 1; b < 52; b++) { int c = cls_of(a, b); combos[c][nc[c]][0] = a; combos[c][nc[c]][1] = b; nc[c]++; }
    static double E[NCLS][NCLS], W[NCLS][NCLS];
    #pragma omp parallel for schedule(dynamic, 1)
    for (int a = 0; a < NCLS; a++) {
        if (!nc[a]) continue;
        for (int b = 0; b < NCLS; b++) {
            if (!nc[b]) continue;
            rng_t r; rseed(&r, seed ^ ((uint64_t)(a * NCLS + b) * 0x9E3779B97F4A7C15ull));
            int disjoint = 0; /* count with representative combo 0 of a (same for every combo of the class by suit symmetry) */
            for (int y = 0; y < nc[b]; y++) { int *x = combos[a][0], *z = combos[b][y]; if (x[0] != z[0] && x[0] != z[1] && x[1] != z[0] && x[1] != z[1]) disjoint++; }
            W[a][b] = (double)nc[a] * disjoint / (1326.0 * 1225.0);
            if (!disjoint) { E[a][b] = 0.5; continue; }
            double sum = 0;
            for (int t = 0; t < trials; t++) {
                int *x = combos[a][rbelow(&r, nc[a])], *z;
                do { z = combos[b][rbelow(&r, nc[b])]; } while (x[0] == z[0] || x[0] == z[1] || x[1] == z[0] || x[1] == z[1]);
                int deck[52], m = 0, h[4] = {x[0], x[1], z[0], z[1]};
                for (int i = 0; i < 52; i++) if (i != h[0] && i != h[1] && i != h[2] && i != h[3]) deck[m++] = i;
                for (int i = 0; i < 5; i++) { int j = i + (int)rbelow(&r, m - i); int tt = deck[i]; deck[i] = deck[j]; deck[j] = tt; }
                int c1[7] = {deck[0], deck[1], deck[2], deck[3], deck[4], h[0], h[1]}, c2[7] = {deck[0], deck[1], deck[2], deck[3], deck[4], h[2], h[3]};
                uint32_t r1 = eval7(c1), r2 = eval7(c2);
                sum += r1 > r2 ? 1.0 : (r1 == r2 ? 0.5 : 0.0);
            }
            E[a][b] = sum / trials;
        }
    }
    FILE *f = fopen(out, "wb"); fwrite(E, 8, NCLS * NCLS, f); fwrite(W, 8, NCLS * NCLS, f); fclose(f);
}

int main(int argc, char **argv) {
    if (argc < 2) return 1;
    if (!strcmp(argv[1], "rank7")) { int c[7]; for (int i = 0; i < 7; i++) c[i] = atoi(argv[2 + i]); printf("%u\n", eval7(c)); return 0; }
    if (!strcmp(argv[1], "gen")) { gen_pool(atoi(argv[2]), atoll(argv[3]), strtoull(argv[4], 0, 10), argv[5]); return 0; }
    if (!strcmp(argv[1], "hueq")) { hueq(atoi(argv[2]), strtoull(argv[3], 0, 10), argv[4]); return 0; }
    if (!strcmp(argv[1], "solve") || !strcmp(argv[1], "eval")) {
        int solving = !strcmp(argv[1], "solve");
        pool_t tr = load_pool(argv[2]); int n = atoi(argv[3]); double S = atof(argv[4]);
        if (tr.n != n) { fprintf(stderr, "pool n mismatch\n"); return 1; }
        if (solving) {
            int iters = atoi(argv[5]); int64_t batch = atoll(argv[6]); uint64_t seed = strtoull(argv[7], 0, 10);
            pool_t ev; int has_ev = argc > 9 && strcmp(argv[9], "-"); if (has_ev) ev = load_pool(argv[9]);
            int nthr = argc > 10 ? atoi(argv[10]) : 6;
            solve(&tr, has_ev ? &ev : NULL, n, S, iters, batch, seed, argv[8], nthr);
        } else {
            build_ids(n); STACK = S; size_t ns = (size_t)NID * NCLS;
            double *sig = malloc(ns * 8), *A = malloc(ns * 16), g[MAXN]; load_strat(argv[5], sig);
            pass(&tr, 0, tr.m, sig, A, argc > 6 ? atoi(argv[6]) : 6); gains(A, sig, g); report("eval", g, 0);
        }
        return 0;
    }
    return 1;
}
