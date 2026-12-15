"""R4-03/05/06 oracle run: exact pose reconstruction (oracle.PlateOracle, ribs
centring as the engine assumes, exact w* for rigid A/B centring) vs the
engine closure bound. Usage: PYTHONPATH=. python reports/r4/oracle_run.py cat_triangles 6 8"""
import sys, math, time
import os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'tests')); sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
import numpy as np
from conftest import build
from acrylic_relief.oracle import PlateOracle, default_dirs
from acrylic_relief.worstcase import piece_envelope, closure, closure_any, MODEL
name=sys.argv[1]; NR=int(sys.argv[2]); NP=int(sys.argv[3])
t=time.time(); des=build(name); print("built",round(time.time()-t,1),flush=True)
tp=des.cfg.tolerances; rng=np.random.default_rng(0)
tot=dict(n=0,inf=0); R=[]; viols=[]
for pid,p in list(des.pieces.items())[:NP]:
    if len(des.own_pins(p))<3: continue
    o=PlateOracle(des,p); N=p.plane.normal; dirs=default_dirs(N)
    env=piece_envelope(des,p)
    bound=np.array([closure(env,N,n)-tp.acrylic_t*abs(n@N) for n in dirs]); ball=closure_any(env)-tp.acrylic_t
    MODEL["plane_change_stretch"]=False
    env0=piece_envelope(des,p); bound0=np.array([closure(env0,N,n)-tp.acrylic_t*abs(n@N) for n in dirs])
    MODEL["plane_change_stretch"]=True
    pr=0; pr0=0; pn=0
    for k in range(NR):
        r=o.realise(rng,extreme=(k%2==0)); tot["n"]+=1
        m=o.max_displacement(r,default_dirs,w_max=0.03,n_w=61)
        if m["exact_violation_mm"] is not None: viols.append(m["exact_violation_mm"])
        if not m["feasible"]:
            tot["inf"]+=1; continue
        mp=m["max_proj"].max(axis=0)
        pr=max(pr,float(np.max(mp/bound))); pr0=max(pr0,float(np.max(mp/bound0))); pn=max(pn,float(m["max_norm"].max()/ball))
    R.append((pid,round(pr,3),round(pr0,3),round(pn,3),env["tilt_error_deg"]))
    print(R[-1],tot,"viol max",max(viols) if viols else None,flush=True)
print("SUMMARY",name,"max dir ratio R4",max(x[1] for x in R),"(without stretch",max(x[2] for x in R),") norm",max(x[3] for x in R),tot,"viol",sorted(viols)[-5:] if viols else None)
