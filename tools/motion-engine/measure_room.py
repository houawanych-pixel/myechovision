import sys,json,numpy as np;sys.path[:0]=['../webpy'];import space,engine,spt,grp
HN=['leftUpperLeg','rightUpperLeg']
class Plain:
    """Joint places only, for measuring."""
    def __init__(s,pos,names,u,off):s.X=np.array(pos,float)*u+off;s.P=np.zeros((len(pos)+1,1));s.n=names
    def at(s,k):return s.X[:,s.n.index(k)]
def live(n):   # how the published site stands them: one left-right number for the whole clip, no depth
    R=json.load(open(f'prev/s2_{n}.json'));W=720 if n in'12345' else 960;tl=[np.linalg.norm([(p[11][i]+p[12][i]-p[23][i]-p[24][i])/2 for i in(0,1)]) for r in R for p in r['px']];m=.49/np.sort(tl)[int(len(tl)*.75)];o=[]
    for r in R:
        k=1.7/r['height'];P=np.array(r['pos'])*k;hx=(np.array(r['px'])[:,23,0]+np.array(r['px'])[:,24,0])/2;o.append(Plain(r['pos'],r['names'],k,np.array([np.median((hx-W/2)*m-P[:,0,0]),0,-P[0,0,2]])))
    return o
def now(n):
    R=json.load(open(f'g_{n}.json'));return R,[Plain(r['pos'],r['names'],r['metre'],0) for r in R['people']]
def over(B):
    w=np.maximum(space.inside(B[0],B[1])[0],space.inside(B[1],B[0])[0]);return f"{np.mean(w>.03)*100:.0f}% of frames, worst {w.max()*100:.0f} cm"
if __name__=='__main__':
    for n in sys.argv[1:]:
        R,N=now(n);L=live(n);g=lambda B,e:space.gap_to(B[e['a']],e['limb'],B[e['b']],e['part'])[0][max(0,e['t']-1):e['t']+2].min()*100
        E=[e for e in R['hits'] if e['ok'] and e['limb'] in space.LIMB];print(f"{n}: through each other {over(L)} -> {over(N)} | hits {len(E)}, average miss {np.mean([abs(g(L,e)) for e in E]) if E else 0:.0f} cm -> {np.mean([abs(g(N,e)) for e in E]) if E else 0:.0f} cm",end=' ')
        if n in spt.YAW:
            X,_=spt.truth(n);T=min(len(X),len(N[0].X));t=spt.rot(X[:T,1]-X[:T,0],spt.YAW[n]);k=slice(0,dict(ang=208,deep=230).get(n,330));e=lambda B:np.linalg.norm(((B[1].at('hips')-B[0].at('hips'))[:T]-t)[k][:,[0,2]],axis=1).mean();print(f"| spacing error {e(L):.2f} m -> {e(N):.2f} m" if n in('diff','same') else f"| spacing error now {e(N):.2f} m",end='')
        print()
