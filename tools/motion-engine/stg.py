"""Strike speed in the picture and in 3D at each stage, against the truth."""
import sys,json,pickle,numpy as np;sys.path[:0]=['../webpy'];import choose,rigid
from audit import Truth,IX
from flick import final
sp=lambda X:np.linalg.norm((X[2:]-X[:-2])/2,axis=1)
for n in('diff','same','ang','twin','miss'):
    S=Truth(n);L=pickle.load(open(f'lk{n}.pkl','rb'))
    for t,a,b in choose.untangle(L,30):L[a],L[b]=L[a][:t]+L[b][t:],L[b][:t]+L[a][t:]
    G=[choose.path(l,960,720) for l in L];D=[choose.nodrop(g[0].copy(),g[1].copy(),g[2].copy(),g[4],30) for g in G];E=[choose.steady(*d,g[4],960,720,30) for d,g in zip(D,G)];C=[rigid.connect(e[0],e[1],d[2],g[4],960,720,30,d[0],None) for e,d,g in zip(E,D,G)];P=json.load(open(f'g_{n}.json'))['people'];O=json.load(open(f'n1/g_{n}.json'))['people']
    for q in S.strikes():
        i,k,t=q['who'],q['limb'],q['peak'];j=IX[k];a,b=max(0,t-14),min(S.T,t+8);h=lambda X:(X[:,23]+X[:,24])/2
        uv=S.uv[k][:,i]-(S.uv['leftUpperLeg'][:,i]+S.uv['rightUpperLeg'][:,i])/2;tr=sp(uv[a:b]).max();t3=sp((S.X[k][:,i]-S.hip(i))[a:b]).max();s=np.median(np.linalg.norm(S.uv['leftLowerLeg'][:,i]-S.uv['leftUpperLeg'][:,i],axis=1));f=lambda X:sp((X[:,j]-h(X))[a:b]).max()/tr
        w=lambda X:sp((X[:,j]-h(X))[a:b]).max();raw=w(G[i][1])
        print(n,q['kind'],'picture: chosen %.2f steady %.2f rig %.2f | 3D of the pose model %.2f steady %.2f rig %.2f | final %.2f was %.2f (3D true %.1f m/s)'%(f(G[i][0]),f(E[i][0]),f(C[i][0]),raw/t3,w(E[i][1])/t3,w(C[i][1])/t3,sp((final(P[i])(k)-final(P[i])('hips'))[a:b]).max()/t3,sp((final(O[i])(k)-final(O[i])('hips'))[a:b]).max()/t3,t3*30),'hidden',int((C[i][2][a:b,j]>0).sum()))
