/* Stage 2: six-player preflop game with a small raise, all-in, call, fold (no limping, no re-raise except all-in).
 *
 *   pfsolve2 tree  S RAISE_TO             print tree size and exit
 *   pfsolve2 solve POOL S RAISE_TO ITERS BATCH OUT.strat OUT.nodes [EVALPOOL] [THREADS]
 *   pfsolve2 eval  POOL S RAISE_TO STRAT [THREADS]
 *
 * Seats 0..5 act in order, seat 4 = small blind (0.5), seat 5 = big blind (1); all stacks S big blinds.
 * Unopened: fold / raise to RAISE_TO / all-in. Facing the raise: fold / call / all-in. Facing an all-in: fold / call.
 * If everyone folds the big blind wins. When betting ends with two or more players left, the leaf is a CHECKED-DOWN SHOWDOWN
 * for the pot (no postflop betting, no folding after the flop): an approximation, since real players with chips behind realise
 * their equity differently.  Deal pool format: same as pfsolve.c (classes and winner masks per subset); n must be 6.
 * Method: CFR+ on the sampled-deal game, linear averaging; best-response gain is exact in the sampled game.
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <omp.h>
#define N 6
#define NCLS 169
#define MAXNODE 400000

typedef struct { int8_t player; int8_t na; int8_t act[3]; int32_t child[3]; int8_t level; int term; uint8_t live; float contrib[N]; } node_t;
static node_t *T; static int NT = 0, NDEC = 0, NTERM = 0; static double S, RAISE;
enum { A_FOLD = 0, A_CALL = 1, A_RAISE = 2, A_ALLIN = 3 };

typedef struct { double contrib[N]; int live, allin, pending, cur_level; double cur; int last; } st_t;

static int next_actor(int pending, int last) { for (int k = 1; k <= N; k++) { int s = (last + k) % N; if (pending >> s & 1) return s; } return -1; }

static int expand(st_t st) {
    int id = NT++; if (NT >= MAXNODE) { fprintf(stderr, "too many nodes\n"); exit(1); }
    node_t *nd = &T[id]; memset(nd, 0, sizeof *nd);
    for (int i = 0; i < N; i++) nd->contrib[i] = (float)st.contrib[i];
    nd->live = (uint8_t)st.live; nd->level = (int8_t)st.cur_level;
    if (__builtin_popcount(st.live) == 1 || st.pending == 0) { nd->term = 1; nd->player = -1; NTERM++; return id; }
    int p = next_actor(st.pending, st.last);
    nd->player = (int8_t)p; NDEC++;
    int na = 0, acts[3];
    acts[na++] = A_FOLD;
    if (st.cur_level == 0) { acts[na++] = A_RAISE; acts[na++] = A_ALLIN; }
    else if (st.cur_level == 1) { acts[na++] = A_CALL; acts[na++] = A_ALLIN; }
    else acts[na++] = A_CALL;
    nd->na = (int8_t)na;
    for (int a = 0; a < na; a++) {
        st_t t = st; t.last = p; int act = acts[a];
        if (act == A_FOLD) { t.live &= ~(1 << p); t.pending &= ~(1 << p); }
        else if (act == A_CALL) { t.contrib[p] = st.cur; t.pending &= ~(1 << p); if (t.contrib[p] >= S) t.allin |= 1 << p; }
        else if (act == A_RAISE) { t.contrib[p] = RAISE; t.cur = RAISE; t.cur_level = 1; t.pending = t.live & ~t.allin & ~(1 << p); }
        else { t.contrib[p] = S; t.cur = S; t.cur_level = 2; t.allin |= 1 << p; t.pending = t.live & ~t.allin & ~(1 << p); }
        int c = expand(t);
        T[id].act[a] = (int8_t)act; T[id].child[a] = c;
    }
    return id;
}

static void build(void) {
    T = malloc(sizeof(node_t) * MAXNODE);
    st_t st; memset(&st, 0, sizeof st);
    st.contrib[N - 2] = 0.5; st.contrib[N - 1] = 1.0; st.live = (1 << N) - 1; st.pending = (1 << N) - 1; st.cur = 1.0; st.cur_level = 0; st.last = N - 1;
    expand(st);
}

/* ---------------------------------------------------------------- pool */
typedef struct { int n; int64_t m; uint8_t *cl; uint8_t *wm; } pool_t;
static pool_t load_pool(const char *path, int64_t limit) {
    FILE *f = fopen(path, "rb"); if (!f) { fprintf(stderr, "cannot open %s\n", path); exit(1); }
    int32_t hdr[2]; int64_t m; pool_t p;
    if (fread(hdr, 4, 2, f) != 2 || fread(&m, 8, 1, f) != 1) exit(1);
    p.n = hdr[0]; if (p.n != N) { fprintf(stderr, "pool must have 6 players\n"); exit(1); }
    int64_t use = (limit > 0 && limit < m) ? limit : m;
    p.m = use; p.cl = malloc((size_t)use * N); p.wm = malloc((size_t)use << N);
    if (fread(p.cl, 1, (size_t)use * N, f) != (size_t)use * N) exit(1);
    fseek(f, 16 + (long)m * N, SEEK_SET);
    if (fread(p.wm, 1, (size_t)use << N, f) != (size_t)use << N) exit(1);
    fclose(f); return p;
}

/* ---------------------------------------------------------------- traversal */
typedef struct { const uint8_t *cl, *wm; const float *sig; double *A; } dctx_t;   /* sig[(node*NCLS+c)*3+a], A same layout */

static void leaf(const dctx_t *d, const node_t *nd, double *u) {
    double pot = 0; for (int i = 0; i < N; i++) pot += nd->contrib[i];
    if (__builtin_popcount(nd->live) == 1) { for (int i = 0; i < N; i++) u[i] = -nd->contrib[i]; u[__builtin_ctz(nd->live)] += pot; return; }
    int W = d->wm[nd->live], nw = __builtin_popcount(W);
    for (int i = 0; i < N; i++) u[i] = -nd->contrib[i] + ((W >> i & 1) ? pot / nw : 0.0);
}

static void rec(const dctx_t *d, int id, double *r, double *out) {
    const node_t *nd = &T[id];
    if (nd->term) { leaf(d, nd, out); return; }
    int p = nd->player, c = d->cl[p], na = nd->na;
    size_t base = ((size_t)id * NCLS + c) * 3;
    double uc[3][N], pr[3];
    double rp = r[p];
    for (int a = 0; a < na; a++) pr[a] = d->sig[base + a];
    for (int a = 0; a < na; a++) { r[p] = rp * pr[a]; rec(d, nd->child[a], r, uc[a]); }
    r[p] = rp;
    double pi = 1.0; for (int k = 0; k < N; k++) if (k != p) pi *= r[k];
    if (pi != 0.0) for (int a = 0; a < na; a++) d->A[base + a] += pi * uc[a][p];
    for (int i = 0; i < N; i++) { double s = 0; for (int a = 0; a < na; a++) s += pr[a] * uc[a][i]; out[i] = s; }
}

static void pass(const pool_t *p, int64_t start, int64_t cnt, const float *sig, double *Atot, int nthr) {
    size_t asz = (size_t)NT * NCLS * 3;
    memset(Atot, 0, asz * sizeof(double));
    #pragma omp parallel num_threads(nthr)
    {
        double *A = calloc(asz, sizeof(double)); dctx_t d = {NULL, NULL, sig, A};
        #pragma omp for schedule(static)
        for (int64_t k = 0; k < cnt; k++) {
            int64_t i = (start + k) % p->m; d.cl = p->cl + i * N; d.wm = p->wm + (i << N);
            double r[N], out[N]; for (int q = 0; q < N; q++) r[q] = 1.0;
            rec(&d, 0, r, out);
        }
        #pragma omp critical
        for (size_t x = 0; x < asz; x++) Atot[x] += A[x];
        free(A);
    }
    for (size_t x = 0; x < asz; x++) Atot[x] /= (double)cnt;
}

static void gains(const double *A, const float *sig, double *g) {
    for (int i = 0; i < N; i++) g[i] = 0;
    for (int id = 0; id < NT; id++) { const node_t *nd = &T[id]; if (nd->term) continue;
        for (int c = 0; c < NCLS; c++) {
            const double *a = A + ((size_t)id * NCLS + c) * 3; const float *s = sig + ((size_t)id * NCLS + c) * 3;
            double base = 0, best = -1e18; for (int k = 0; k < nd->na; k++) { base += s[k] * a[k]; if (a[k] > best) best = a[k]; }
            g[nd->player] += best - base;
        } }
}
static void report(const char *tag, const double *g, int it) { double mx = 0; printf("%s iter %d gains:", tag, it); for (int i = 0; i < N; i++) { printf(" %.5f", g[i]); if (g[i] > mx) mx = g[i]; } printf("  max %.5f\n", mx); fflush(stdout); }

static void save(const char *path, const float *s) { FILE *f = fopen(path, "wb"); int32_t h[3] = {NT, NCLS, 3}; fwrite(h, 4, 3, f); fwrite(s, 4, (size_t)NT * NCLS * 3, f); fclose(f); }
static void dump_nodes(const char *path) {
    FILE *f = fopen(path, "w");
    for (int id = 0; id < NT; id++) { const node_t *nd = &T[id]; if (nd->term) continue;
        fprintf(f, "%d %d %d %d", id, nd->player, nd->level, nd->na);
        for (int a = 0; a < nd->na; a++) fprintf(f, " %d:%d", nd->act[a], nd->child[a]);
        fprintf(f, "\n"); }
    fclose(f);
}
static void load(const char *path, float *s) { FILE *f = fopen(path, "rb"); int32_t h[3]; if (!f || fread(h, 4, 3, f) != 3) exit(1); if (fread(s, 4, (size_t)NT * NCLS * 3, f) != (size_t)NT * NCLS * 3) exit(1); fclose(f); }

int main(int argc, char **argv) {
    if (argc < 4) return 1;
    S = atof(argv[argc > 2 && !strcmp(argv[1], "tree") ? 2 : 3]);
    if (!strcmp(argv[1], "tree")) { RAISE = atof(argv[3]); build(); printf("S=%g raise=%g nodes %d decision %d terminal %d\n", S, RAISE, NT, NDEC, NTERM); return 0; }
    RAISE = atof(argv[4]); build();
    int64_t lim = getenv("PF2_M") ? atoll(getenv("PF2_M")) : 0; pool_t tr = load_pool(argv[2], lim);
    size_t ns = (size_t)NT * NCLS * 3;
    float *sig = malloc(ns * 4), *savg = malloc(ns * 4); double *A = malloc(ns * 8), *R = calloc(ns, 8), *sbar = calloc(ns, 8), g[N];
    if (!strcmp(argv[1], "eval")) { int nthr = argc > 6 ? atoi(argv[6]) : 6; load(argv[5], sig); pass(&tr, 0, tr.m, sig, A, nthr); gains(A, sig, g); report("eval", g, 0); return 0; }
    int iters = atoi(argv[5]); int64_t batch = atoll(argv[6]); const char *out = argv[7], *nodes = argv[8];
    pool_t ev; int has_ev = argc > 9 && strcmp(argv[9], "-"); if (has_ev) ev = load_pool(argv[9], lim);
    int nthr = argc > 10 ? atoi(argv[10]) : 6;
    if (batch <= 0 || batch > tr.m) batch = tr.m;
    printf("S=%g raise=%g nodes %d decision %d terminal %d pool %lld batch %lld\n", S, RAISE, NT, NDEC, NTERM, (long long)tr.m, (long long)batch); fflush(stdout);
    dump_nodes(nodes);
    for (int id = 0; id < NT; id++) for (int c = 0; c < NCLS; c++) { int na = T[id].na; for (int a = 0; a < 3; a++) sig[((size_t)id * NCLS + c) * 3 + a] = a < na ? 1.0f / na : 0; }
    double wsum = 0; int64_t pos = 0; int ck = iters / 5 > 0 ? iters / 5 : 1;
    for (int t = 1; t <= iters; t++) {
        pass(&tr, pos, batch, sig, A, nthr); pos = (pos + batch) % tr.m;
        for (int id = 0; id < NT; id++) { const node_t *nd = &T[id]; if (nd->term) continue;
            for (int c = 0; c < NCLS; c++) {
                size_t b = ((size_t)id * NCLS + c) * 3; double base = 0; for (int a = 0; a < nd->na; a++) base += sig[b + a] * A[b + a];
                double tot = 0;
                for (int a = 0; a < nd->na; a++) { double v = R[b + a] + A[b + a] - base; R[b + a] = v > 0 ? v : 0; tot += R[b + a]; sbar[b + a] += (double)t * sig[b + a]; }
                for (int a = 0; a < nd->na; a++) sig[b + a] = tot > 1e-15 ? (float)(R[b + a] / tot) : 1.0f / nd->na;
            } }
        wsum += t;
        if (t % ck == 0 || t == iters) {
            for (size_t x = 0; x < ns; x++) savg[x] = (float)(sbar[x] / wsum);
            const pool_t *e = has_ev ? &ev : &tr; pass(e, 0, e->m, savg, A, nthr); gains(A, savg, g); report(has_ev ? "avg(holdout)" : "avg(train)", g, t); save(out, savg);
        }
    }
    for (size_t x = 0; x < ns; x++) savg[x] = (float)(sbar[x] / wsum);
    save(out, savg); pass(&tr, 0, tr.m, savg, A, nthr); gains(A, savg, g); report("FINAL train", g, iters);
    if (has_ev) { pass(&ev, 0, ev.m, savg, A, nthr); gains(A, savg, g); report("FINAL holdout", g, iters); }
    return 0;
}
