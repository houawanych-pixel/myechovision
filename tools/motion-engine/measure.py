"""Before and now on the same real footage."""
import json,pickle,numpy as np,sys
I=[11,12,13,14,15,16,23,24,25,26,27,28]
def m2(px,ok):   # flicker in the picture: how much joints jump back and forth, % of body height a frame
    s=np.median(np.linalg.norm((px[:,11]+px[:,12]-px[:,23]-px[:,24])/2,axis=1))*3.4;d=np.diff(px[:,I],axis=0);a=d[1:];b=d[:-1];back=((a*b).sum(2)<0)&(np.linalg.norm(a,axis=2)>.02*s)&(np.linalg.norm(b,axis=2)>.02*s);g=ok[2:]&ok[1:-1]&ok[:-2];return 100*np.linalg.norm(a-b,axis=2)[g].mean()/s,100*back[g].mean()
def blen(w):
    P=[(11,13),(13,15),(12,14),(14,16),(23,25),(25,27),(24,26),(26,28)];l=np.array([np.linalg.norm(w[:,a]-w[:,b],axis=1) for a,b in P]);return 100*np.mean(l.std(1)/l.mean(1))
def m3(r):
    P=np.array(r['pos'])/r['height'];q=np.array(r['q']);j=np.linalg.norm(np.diff(P-P[:,:1],2,axis=0),axis=2).mean()*1000;h=q[:,r['qn'].index('head')];turn=np.degrees(2*np.arccos(np.clip(abs((h[1:]*h[:-1]).sum(1)),0,1)));return j,int((turn>15).sum()),100*max(0,-P[:,:,1].min())
tot={}
for n in sys.argv[1:]:
    old=pickle.load(open(f'real{n}.pkl','rb'));so=json.load(open(f'sol{n}.json'));sn=json.load(open(f's2_{n}.json'))
    for k in(0,1):
        ok=np.array([c is not None for c in old[k]]);t=np.arange(len(ok));px=np.array([c['px'] if c else np.full((33,2),0.) for c in old[k]]);px=np.stack([np.stack([np.interp(t,t[ok],px[ok,j,a]) for a in(0,1)],1) for j in range(33)],1);w=np.array([c['world'] for c in old[k] if c])
        a=m2(px,ok);nx=np.array(sn[k]['px']);b=m2(nx,np.ones(len(nx),bool));c,d=m3(so[k]),m3(sn[k]);s=np.array(sn[k]['state'])[:,I]
        print(f"section {n} {'her' if k==0 else 'him'}: wireframe jump {a[0]:.1f} -> {b[0]:.1f}, back-and-forth {a[1]:.1f}% -> {b[1]:.1f}%, lost {100*(~ok).mean():.0f}% -> {100*(1-sn[k]['tracked']/sn[k]['total']):.0f}%, limb length change {blen(w):.0f}% | final shake {c[0]:.0f} -> {d[0]:.0f}, head snaps {c[1]} -> {d[1]}, under floor {c[2]:.1f}% -> {d[2]:.1f}% | joints estimated {100*(s==1).mean():.0f}% off picture {100*(s==2).mean():.0f}%")
