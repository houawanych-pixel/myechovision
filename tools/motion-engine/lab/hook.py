"""Elbow bend against the truth on films of real captured fighters: in space and from above."""
import sys,json,numpy as np;sys.path[:0]=['../webpy']
from flick import final;from brain import bent;from audit import rot;from boxaudit import VIEW
f=np.array([1,0,1])
def go(pre):
    o={}
    for n in VIEW:
        g=json.load(open(n+'.json'));X={k:rot(np.array([[p[k][2:] for p in q] for q in g]),VIEW[n]) for k in g[0][0]}
        for i,P in enumerate(json.load(open(f'{pre}{n}.json'))['people']):
            at=final(P);st=np.array(P['state'])
            for s,j in(('left',15),('right',16)):
                q=[at(s+x) for x in('UpperArm','LowerArm','Hand')];t=[X[s+x][:len(q[0]),i] for x in('UpperArm','LowerArm','Hand')];m=min(len(q[0]),len(t[0]));q=[v[:m] for v in q];t=[v[:m] for v in t];h=st[:m,j]>0
                a,b=bent(*q),bent(*t);c,d=bent(*[v*f for v in q]),bent(*[v*f for v in t])
                for nm,k in(('seen',~h),('hidden',h)):
                    for w,x,y in(('3D',a,b),('above',c,d)):o.setdefault((nm,w),[]).append(np.c_[x[k],y[k]])
    for k,v in o.items():v=np.concatenate(v);print(pre,*k,'n',len(v),'ours typical %.0f true %.0f | error %.0f | bias %+.0f'%(np.median(v[:,0]),np.median(v[:,1]),np.abs(v[:,0]-v[:,1]).mean(),(v[:,0]-v[:,1]).mean()))
if __name__=="__main__":
    for p in sys.argv[1:]:go(p)
