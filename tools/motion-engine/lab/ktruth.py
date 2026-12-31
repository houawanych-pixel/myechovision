"""Feet in the kicks of known fights: distance to the truth in the kicker's frame, with and without the outside rule."""
import sys,io,contextlib,json,numpy as np;sys.path[:0]=['../webpy'];import runall,strike
from audit import Truth;from flick import final
l,g=strike.land,strike.give
for on in(0,1):
    strike.land=l if on else (lambda *a:[]);strike.give=g if on else (lambda *a:[]);o=[]
    for n in 'diff same ang twin deep miss'.split():
        with contextlib.redirect_stdout(io.StringIO()):R=runall.run(n)
        S=Truth(n);r=[]
        for e in R['hits']:
            if 'foot' in e['limb'] and e['a']<2:
                s,k=e['limb'].split()[0],e['a'];w=slice(max(0,e['t3']-6),e['t3']+7);at=final(R['people'][k]);a=(at(s+'Foot')-at('hips'))[w];t=(S.X[s+'Foot'][:,k]-S.hip(k))[w];m=min(len(a),len(t));r.append((e['t3'],e.get('name'),e['sure'],round(float(np.linalg.norm(a[:m]-t[:m],axis=1).mean()*100))))
        o+= [x[3] for x in r];print(on,n,r)
    print('mean',np.mean(o))
