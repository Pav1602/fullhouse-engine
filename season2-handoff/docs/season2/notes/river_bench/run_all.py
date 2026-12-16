import subprocess, json, statistics as st, sys
rows=[]
for kind in ("random300-600","uniform_all","strength_biased"):
    for cut in (0,250):
        rs=[]
        for seed in range(5):
            o=subprocess.run(["python3","bench_solver.py",kind,str(cut),str(seed),"30"],capture_output=True,text=True,timeout=120)
            rs.append(json.loads(o.stdout.strip().splitlines()[-1]))
        rows.append(((kind,cut),rs))
json.dump(rows,open("results_part2.json","w"))
def med(x): return st.median(x)
print("kind,cut,N(med),ms/iter wall med,cpu med | expl% @25,50,100,200,500 (median) | to<1%: iters, wall s, cpu s (median; n reached) | to<0.3%")
for (kind,cut),rs in rows:
    N=med([r["N"] for r in rs]); ms=med([r["ms_iter_wall"] for r in rs]); cms=med([r["ms_iter_cpu"] for r in rs])
    ex=[med([r["expl_pct_at"][k] for r in rs]) for k in ("25","50","100","200","500")]
    s=f"{kind},{cut},{N:.0f},{ms:.2f},{cms:.2f} | "+" ".join(f"{e:.3f}" for e in ex)+" | "
    for th in ("1.0","0.3"):
        hit=[r["thresholds"][th] for r in rs if r["thresholds"][th]]
        if hit: s+=f"{med([h[0] for h in hit]):.0f} it, {med([h[1] for h in hit]):.3f}s, {med([h[2] for h in hit]):.3f}s (n={len(hit)}/5; max wall {max(h[1] for h in hit):.3f}) | "
        else: s+="not reached | "
    print(s)
