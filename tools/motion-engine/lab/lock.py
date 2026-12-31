"""Hidden and off-screen legs on the film: how often they switch sides, how fast they swing, and how much of the body's outline the legs explain."""
import json,sys,pickle,numpy as np;sys.path[:0]=['../webpy'];import outline
from outline import seg
def run(pre):
    sw=0;fast=0;N=0;cov=[];fl=[]
    for n in '12345':
        Q=json.load(open(f'{pre}{n}.json'))['people'];K=pickle.load(open(f'lkm{n}.pkl','rb'));M=[outline.unpack(k,720,1280) for k in K];g=M[0][1]
        for p in(0,1):
            P=np.array(Q[p]['px'],float);S=np.array(Q[p]['state']);tr=np.median(np.linalg.norm((P[:,11]+P[:,12]-P[:,23]-P[:,24])/2,axis=1))
            for h,k,a in((23,25,27),(24,26,28)):
                hid=(S[:,a]>0);d=(P[:,a]-P[:,h])/tr;hid&=np.arange(len(P))<(196 if (n,p)==('5',1) else 999);x=d[:,0]
                side=0
                for t in range(1,len(P)):
                    if not(hid[t] and hid[t-1]):side=0;continue
                    N+=1;fast+=np.linalg.norm(d[t]-d[t-1])>.12
                    s=np.sign(x[t]) if abs(x[t])>.25 else 0
                    if s and side and s!=side:sw+=1
                    side=s or side
            for t in range(0,len(P),3):
                m,o=M[p][0][t],M[1-p][0][t]
                if m is None or (n=='5' and p==1 and t>195):continue
                Y,X=np.where(m if o is None else m&~o);c=np.stack([(X+.5)*g,(Y+.5)*g],1);hy=P[t,[23,24],1].max();c=c[c[:,1]>hy+.35*tr]
                if len(c)<30:continue
                D=np.min([seg(c,P[t,i],P[t,j]) for i,j in((23,25),(25,27),(24,26),(26,28),(27,31),(28,32),(27,29),(28,30))],0);cov.append((D<.15*tr).mean())
    print(pre,'frames with a hidden leg',N,'| side switches',sw,'| sudden swings',fast,'| leg outline explained %.1f%%'%(100*np.mean(cov)),'worst tenth %.0f%%'%(100*np.percentile(cov,10)))
for p in sys.argv[1:]:run(p)
