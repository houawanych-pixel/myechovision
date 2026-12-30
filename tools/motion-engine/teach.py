"""Make the brain's memory from the captures. teach.py out.npz [subjects to leave out, for honest tests]"""
import sys,numpy as np;sys.path[:0]=['../webpy'];import cmu,brain
from school import FIGHT,KICK,path
from mk_box import land
def build(leave=(),n=5000,seed=0):
    P=[];K=[];G=[]
    for q in FIGHT+KICK:
        if int(q.split('_')[0]) in leave:continue
        X=cmu.read(path(q));w=land(X);w=w[:,:33];d,t=brain.poses(w);d,t=d[::2],t[::2];P.append(d);K.append(t);G.append(np.full(len(d),0 if q in FIGHT else 1))
    d,t,g=np.concatenate(P),np.concatenate(K),np.concatenate(G)
    M=np.array([-1,1,1.]);dm=d[:,brain.MIR]*M;tm=t.copy();tm=np.concatenate([(t[:,:3]*[1,-1,-1]),(t[:,3:]*[-1,1,1])],1);d=np.r_[d,dm];t=np.r_[t,tm];g=np.r_[g,g]
    # keep moments that differ from each other: farthest-first
    rng=np.random.default_rng(seed);F=np.c_[d.reshape(len(d),-1),t*.7].astype(np.float32);i=[int(rng.integers(len(F)))];m=((F-F[i[0]])**2).sum(1)
    while len(i)<min(n,len(F)):j=int(m.argmax());i.append(j);m=np.minimum(m,((F-F[j])**2).sum(1))
    print('moments',len(F),'kept',len(i),'farthest left %.3f'%m.max()**.5,'kicks',int(g[i].sum()));return dict(d=np.round(d[i]*127).astype(np.int8),t=np.round(np.clip(t[i],-1,1)*127).astype(np.int8),tag=g[i].astype(np.int8))
if __name__=='__main__':np.savez_compressed(sys.argv[1],**build([int(x) for x in sys.argv[2:]]))
