"""Any number of people. Each has a memory (look, place, pose, size); each frame the pose model looks several times exactly where that person should be."""
import sys,pickle,time,numpy as np,cv2;sys.path.insert(0,'../fight')
from fight import CORE,BODY,look_of,look_gap,reach
from direct import Pose
T4=[11,12,23,24]
BODYLINES=((23,25),(25,27),(24,26),(26,28),(11,23),(12,24),(11,24),(12,23))
class Person:
    def __init__(s,box):s.box=box;s.P=None;s.V=np.zeros((33,2));s.look=None;s.n=0;s.lost=0;s.size=box[3]*.95;s.last=np.array([box[0]+box[2]/2,box[1]+box[3]/2]);s.home=[];s.leg=None;s.down=0;s.go=np.zeros(2);s.face=None;s.close=0.
def lean(p):
    v=(p[11]+p[12]-p[23]-p[24])/2;return float(np.degrees(np.arctan2(v[0],-v[1])))
wrap=lambda a:(a+180)%360-180
def stolen(p,o,z):
    """Legs of p (0 left, 1 right) that lie on a leg of the other person."""
    r=[]
    for i,(k,a) in enumerate(((25,27),(26,28))):
        for K,A in((25,27),(26,28)):
            u,v=p[a]-p[k],o[A]-o[K];c=(u@v)/(np.linalg.norm(u)*np.linalg.norm(v)+1e-6)
            if np.linalg.norm(p[a]-o[A])<.07*z and np.linalg.norm(p[k]-o[K])<.2*z and c>.8:r.append(i);break
    return r
def hide(im,M,o,z):
    """Blur the other person's legs out of the small picture."""
    q=o@M[:,:2].T+M[:,2];w=max(3,int(.1*z*np.hypot(*M[0,:2])));m=np.zeros(im.shape[:2],np.uint8)
    for a,b in((25,27),(26,28),(27,31),(28,32)):cv2.line(m,tuple(int(x) for x in q[a]),tuple(int(x) for x in q[b]),255,w)
    m=cv2.GaussianBlur(m,(0,0),2)[...,None]/255.;return (im*(1-m)+cv2.blur(im,(61,61))*m).astype(np.uint8)
def cover(im,M,o,z):
    """Blur a whole person out of the small picture, so that whoever is behind can be found."""
    q=o@M[:,:2].T+M[:,2];k=z*np.hypot(*M[0,:2]);m=np.zeros(im.shape[:2],np.uint8);P=lambda x:tuple(int(v) for v in x)
    for a,b,w in((25,27,.085),(26,28,.085),(27,31,.07),(28,32,.07),(23,25,.115),(24,26,.115),(11,13,.075),(12,14,.075),(13,15,.065),(14,16,.065),(15,19,.06),(16,20,.06)):cv2.line(m,P(q[a]),P(q[b]),255,max(3,int(w*k)))
    cv2.fillConvexPoly(m,cv2.convexHull(np.array([P(q[j]) for j in(11,12,23,24)],np.int32)),255);cv2.polylines(m,[cv2.convexHull(np.array([P(q[j]) for j in(11,12,23,24)],np.int32))],True,255,max(3,int(.07*k)));h=(q[7]+q[8])/2;cv2.line(m,P((q[11]+q[12])/2),P(h),255,max(3,int(.08*k)));cv2.circle(m,P(h*.7+q[0]*.3),max(3,int(.085*k)),255,-1)
    m=cv2.GaussianBlur(m,(0,0),2)[...,None]/255.;return (im*(1-m)+cv2.blur(im,(61,61))*m).astype(np.uint8)
def onleg(v,B,z,S=((23,25),(25,27),(24,26),(26,28))):
    """Is this point on one of the other person's legs?"""
    for a,b in S:
        d=B[b]-B[a];k=np.clip((v-B[a])@d/(d@d+1e-6),0,1)
        if np.linalg.norm(v-B[a]-k*d)<.06*z:return True
    return False
def facing(q):
    """Which way the body looks, seen from above: across the hips and shoulders in the model's own 3D."""
    w=q['world'];d=(w[11]+w[23]-w[12]-w[24])[[0,2]];n=np.linalg.norm(d);return d/n if n>.12 else None
def borrowed(p,o,z):
    """A leg stretched out to the side whose knee and ankle both lie on the other person's legs is that person's leg."""
    r=[]
    for h,k,a in((23,25,27),(24,26,28)):
        v=p[a]-p[h]
        if abs(v[0])>.6*abs(v[1]) and np.linalg.norm(v)>.12*z and (onleg(p[k],o,1.6*z) and onleg(p[a],o,1.6*z) or np.linalg.norm(v)>.33*z and onleg(p[k],o,1.8*z,BODYLINES) and onleg(p[a],o,1.8*z,BODYLINES)):r.append((h,k,a))
    return r
class Tracker:
    def __init__(s,boxes,W,H,net):s.F=[Person(b) for b in boxes];s.W=W;s.H=H;s.net=net;s.t=0;s.weak=[False]*len(boxes)
    def predict(s,f):
        if f.P is None:return None
        h=f.V[T4].mean(0);return f.P+(0 if f.lost else .5*h+.5*np.clip(f.V,-.12*f.size,.12*f.size))
    def cost(s,p,look,f,pred,tell,face=None):
        z=f.size;hp=lambda q:q-(q[23]+q[24]+q[11]+q[12])/4;g=look_gap(look,f.look);d=np.linalg.norm(p[CORE]-pred[CORE],axis=1).mean()/z
        return d/(1+.25*min(f.lost,8))*1.6+1.5*max(0,d-.14-.05*min(f.lost,8))+np.linalg.norm(hp(p)[BODY]-hp(pred)[BODY],axis=1).mean()/z*.7+(0 if g is None else min(g/40,1.5)*tell)+.8*max(0,abs(np.log(max(reach(p),1)/z))-.15)+(0 if face is None or f.face is None else .4*f.close*max(0,.8-face@f.face)/(1+.06*f.lost))
    def step(s,rgb,full=True):
        lab=cv2.cvtColor(rgb,cv2.COLOR_RGB2LAB).astype(np.float32);F=s.F;N=len(F);pred=[s.predict(f) for f in F];out=[];s.t+=1;tell=[]
        for k in range(N):
            g=[look_gap(F[k].look,F[j].look) for j in range(N) if j!=k];g=[x for x in g if x is not None];tell.append(float(np.clip((min(g)-6)/22,0,1)) if g else 0)
        bb=[None if p is None else (p[BODY].min(0),p[BODY].max(0)) for p in pred];near=lambda a,b:bb[a] is not None and bb[b] is not None and bool(np.all(np.minimum(bb[a][1],bb[b][1])+.12*F[a].size>np.maximum(bb[a][0],bb[b][0])-.12*F[a].size))
        for k,f in enumerate(F):   # which way someone faces only settles it while two bodies are on top of each other
            d=[np.linalg.norm((pred[k]-pred[j])[T4].mean(0))/f.size for j in range(N) if j!=k and pred[k] is not None and pred[j] is not None];f.close=float(np.clip((.45-min(d))/.25,.12,1)) if d else 0.
        for k,f in enumerate(F):
            p=pred[k];L=[]
            if p is None:
                x,y,w,h=f.box;c=(x+w/2,y+h*.52);Z=max(w,h);best=None
                for z in(1.,1.2,1.45):
                    for r in(0,) if h>w*.9 else (0,90,-90):
                        q=s.net(rgb,c,z*Z,r);q['cost']=0;v=q['score']*q['vis'][BODY].mean();best=(v,q) if best is None or v>best[0] else best
                p=best[1]['px'] if best[0]>.25 else None
                if p is None:out.append([]);continue
                f.size=max(reach(p),.45*Z)
            c=p[[23,24]].mean(0);z=f.size;ti=lean(p);up=np.clip(ti,-180,180)
            tries=[(c,1.14*z,up,0)]
            if full:
                tries+=[(c,1.14*z,up*.5-20*(s.t%2),0),(c,1.14*z,up*.5+20*(s.t%2),1),(c,1.38*z,0 if abs(up)<40 else up,1)]
                if abs(up)>35:tries+=[(c,1.14*z,0,0)]
                if len(f.home)>4 and (s.t%3==0 or f.lost):tries+=[(np.median([h[0] for h in f.home],0),1.2*np.median([h[1] for h in f.home]),0 if abs(up)<50 else up,0)]
                if f.lost or s.weak[k]:   # down, or slipping away: search around the last sure place, in every direction a body can lie
                    q=np.clip(f.last,[.05*s.W,.05*s.H],[.95*s.W,.95*s.H]);tries+=[(q,1.1*z,r,0) for r in(0,up,60,-60,100,-100)]
            for i,(c,sz,r,fl) in enumerate(tries):
                q=s.net(rgb,c,sz,r,bool(fl))
                if q['score']<.5 or q['trunk']<.5 or (f.n>5 and not .45<reach(q['px'])/z<1.9):continue
                lk=look_of(lab,q['px'],s.W,s.H);fc=facing(q);me=s.cost(q['px'],lk,f,p,tell[k],fc);ot=min([s.cost(q['px'],lk,F[j],pred[j],tell[j],fc) for j in range(N) if j!=k and pred[j] is not None] or [9])
                if me<ot*(.92 if not f.lost else .7) and me<1.15+.1*min(f.lost,6):q['cost']=float(me);L.append(q)
            if full and L and f.n>2:   # both legs in one place and one of them doubtful: it may be up in a kick. Look again, to both sides and tilted
                q=min(L,key=lambda q:q['cost']-.5*q['vis'][BODY].mean());sep=lambda q:np.linalg.norm(q['px'][27]-q['px'][28])/z
                if (sep(q)<.14 and q['vis'][[27,28]].min()<.75 or max(x['vis'][25:29].min() for x in L)<.45 and True) and abs(lean(q['px']))<60:
                    c=q['px'][[23,24]].mean(0);others=[pred[j] for j in range(N) if j!=k and pred[j] is not None]
                    for dx,sz,r,fl in((.18,1.38,up*.5+15,1),(-.18,1.38,up*.5-15,1),(.18,1.7,up*.5+15,0),(-.18,1.7,up*.5-15,0)):
                        q=s.net(rgb,c+[dx*z,-.08*z],sz*z,r,bool(fl))
                        if q['score']<.5 or q['trunk']<.5 or not .45<reach(q['px'])/z<1.9 or sep(q)<.2 or min(q['vis'][27],q['vis'][28])<.5 or any(borrowed(q['px'],top_,z) for top_ in others):continue
                        lk=look_of(lab,q['px'],s.W,s.H);fc=facing(q);me=s.cost(q['px'],lk,f,p,tell[k],fc);ot=min([s.cost(q['px'],lk,F[j],pred[j],tell[j],fc) for j in range(N) if j!=k and pred[j] is not None] or [9])
                        if me<ot*.92 and me<1.15+.1*min(f.lost,6):q['cost']=float(me);L.append(q)
            out.append(L)
        # two people cannot be one body: whoever was sure of it a moment ago keeps it, a lost person never takes it over
        for a in range(N):
            for b in range(N):
                if a==b or pred[a] is None or pred[b] is None or not out[b]:continue
                B=min(out[b],key=lambda q:q['cost']);z=F[b].size;apart=np.linalg.norm(pred[a][CORE]-pred[b][CORE],axis=1).mean()/z
                def same(x):
                    d=np.linalg.norm(x['px'][CORE]-B['px'][CORE],axis=1).mean()/z
                    if F[a].down and abs(lean(B['px']))<45 and sum(onleg(x['px'][j],B['px'],1.7*z,BODYLINES) for j in T4)>=2:return True   # someone on the floor does not hop onto a standing body
                    if (F[a].lost>F[b].lost or x['cost']>B['cost']) and any(np.linalg.norm(x['px'][J].mean(0)-B['px'][J].mean(0))<.075*z for J in([0,7,8],[11,12])) and np.linalg.norm(x['px'][[0,11,12]]-B['px'][[0,11,12]],axis=1).mean()<.11*z:return True   # his head and shoulders on her hips
                    return d<(.2 if F[a].lost else .11) and apart>1.4*d and (F[a].lost>F[b].lost or F[a].lost==F[b].lost and x['cost']>B['cost'])
                out[a]=[x for x in out[a] if not same(x)]
        # hidden behind somebody: blur that body out and look for what is left
        if full:
            for a in range(N):
                if pred[a] is None or out[a] or s.t%2 and F[a].lost>30:continue
                f=F[a];z=f.size
                for b in range(N):
                    if a==b or not out[b] or pred[b] is None or out[a]:continue
                    B=min(out[b],key=lambda q:q['cost']-.5*q['vis'][BODY].mean())['px'];hb=B[[23,24]].mean(0);c0=pred[a][[23,24]].mean(0)
                    if not np.all(np.abs(c0-hb)<[.75*z,1.1*z]):continue
                    up=lean(pred[a]);side=np.sign(f.go[0]) or np.sign(c0[0]-hb[0]) or 1
                    for c,sz,r,fl in((c0,1.14,up,0),(c0,1.2,up*.5,1),(np.array([hb[0]+side*.22*z,c0[1]]),1.14,up*.5,0),(np.array([hb[0]-side*.22*z,c0[1]]),1.14,up*.5,0)):
                        q=s.net(rgb,c,sz*z,r,bool(fl),lambda im,M:cover(im,M,B,F[b].size))
                        if q['score']<.5 or q['trunk']<.5 or not .55<reach(q['px'])/z<1.6:continue
                        lk=look_of(lab,q['px'],s.W,s.H);fc=facing(q);me=s.cost(q['px'],lk,f,pred[a],tell[a],fc);ot=s.cost(q['px'],lk,F[b],pred[b],tell[b],fc)
                        if me<ot*.92 and me<1.15+.02*min(f.lost,15) and np.linalg.norm(q['px'][CORE]-B[CORE],axis=1).mean()>.09*z:q['cost']=float(me);out[a].append(q)
        # a leg cannot belong to two people: the one whose leg was there before keeps it, the other is looked at again with it hidden
        if full:
            top=[min(o,key=lambda q:q['cost']-.5*q['vis'][BODY].mean()) if o else None for o in out]
            for a in range(N):
                for b in range(N):
                    if a==b or top[a] is None or top[b] is None or F[a].leg is None or F[b].leg is None:continue
                    for q in out[a]:
                        for h,k_,a_ in borrowed(q['px'],top[b]['px'],F[a].size):q['vis']=q['vis'].copy();q['vis'][[k_,a_,a_+2,a_+4]]*=.08
                    z=F[a].size;B=top[b]['px'];hip=lambda p:p[[23,24]].mean(0);hit=[(q,stolen(q['px'],B,z)) for q in out[a]]
                    def mine(k,p,i):j=(27,28)[i];return min(np.linalg.norm(p[j]-hip(p)-F[k].leg[x]) for x in(0,1))
                    bad=0
                    for q in out[a]:   # someone lying down next to a standing pair of legs: do not borrow those legs
                        if abs(lean(q['px']))>50 and abs(lean(B))<45:
                            on=[j for j in(25,26,27,28) if onleg(q["px"][j],B,1.7*z)]
                            if on:
                                bad+=1
                                q['vis']=q['vis'].copy()
                                for j in on:
                                    for m in((25,27,29,31) if j%2 else (26,28,30,32)):
                                        if m>=j:q['vis'][m]*=.08
                    for q,r in hit:
                        for i in r:
                            A=q['px'];jb=min((0,1),key=lambda i2:np.linalg.norm(B[(27,28)[i2]]-A[(27,28)[i]]))
                            if mine(a,A,i)>1.3*mine(b,B,jb)+.04*z:q['vis']=q['vis'].copy();q['vis'][[(25,27,29,31),(26,28,30,32)][i],]*=.08;bad+=1
                    if bad:
                        p=pred[a];c=hip(p);up=lean(p)
                        for sz,r,fl in((1.14,up,1),(1.14,up,0),(1.,up*.5,0)):
                            q=s.net(rgb,c,sz*z,r,bool(fl),lambda im,M:hide(im,M,B,z))
                            if q['score']<.5 or q['trunk']<.5 or not .45<reach(q['px'])/z<1.9 or np.linalg.norm(q['px'][CORE]-p[CORE],axis=1).mean()>.15*z or stolen(q['px'],B,z) or abs(lean(q['px']))>50 and abs(lean(B))<45 and any(onleg(q['px'][j],B,1.7*z) for j in(25,26,27,28)):continue
                            q['cost']=float(top[a]['cost']+.05);out[a].append(q)
        for k,f in enumerate(F):
            if not out[k]:
                f.lost+=1;s.weak[k]=True
                if f.P is not None and f.lost<=15:f.V=f.V*.6;f.P=f.P+f.go;f.go=f.go*(.97 if any(near(k,j) for j in range(N) if j!=k) else .7)
                continue
            q=min(out[k],key=lambda q:q['cost']-.5*q['vis'][BODY].mean());p=q['px']
            v=np.zeros((33,2)) if f.P is None else (np.repeat(((p-f.P)[T4].mean(0)/(f.lost+1))[None],33,0) if f.lost else p-f.P)
            f.V=.5*f.V+.5*v;f.go=.8*f.go+.2*np.clip(v[T4].mean(0),-.08*f.size,.08*f.size);fc=facing(q)
            if fc is not None:m=fc if f.face is None else .65*f.face+.35*fc;f.face=m/(np.linalg.norm(m)+1e-6)
            f.P=p;f.lost=0;f.n+=1;z=reach(p);f.size=.97*f.size+.03*z if f.n>5 else max(z,.6*f.size)
            ok=q['vis'][[27,28]]>.5;g=p[[27,28]]-p[[23,24]].mean(0)
            if f.leg is None:f.leg=g.copy()
            f.down=25 if abs(lean(p))>50 or max(g[:,1])<.28*f.size and q['vis'][T4].mean()>.5 else max(0,f.down-1)
            f.leg[ok]=g[ok]
            f.last=p[T4].mean(0);s.weak[k]=q['vis'][T4].mean()<.6 or q['cost']>.5
            if .72<z/f.size<1.4 and q['vis'][T4].mean()>.5:f.home=(f.home+[(p[[23,24]].mean(0),f.size)])[-12:]
            if f.look is None or not any(near(k,j) for j in range(N) if j!=k):
                l=look_of(lab,p,s.W,s.H);f.look=l if f.look is None else np.where(np.isnan(f.look),l,np.where(np.isnan(l),f.look,f.look*.94+l*.06 if f.n>12 else f.look*.7+l*.3))
        return out
def clip(p,a=0,b=10**9):
    c=cv2.VideoCapture(p);i=0
    while i<b:
        ok,x=c.read()
        if not ok:return
        if i>=a:yield x
        i+=1
if __name__=='__main__':
    import json
    SH={'1':(0,279,[0,250,400,920],[360,170,360,1080]),'2':(296,376,[160,220,220,830],[430,220,290,930]),'3':(434,579,[20,230,360,930],[370,190,350,1060]),'4':(594,800,[30,215,270,900],[490,270,230,830]),'5':(877,1100,[20,240,350,900],[400,200,320,1030])};net=Pose('heavy.onnx')
    for n in sys.argv[1:]:
        if n in SH:a,b,*B=SH[n];G=clip('../fight/r30.mp4',a,b);W,H=720,1280
        else:
            g=json.load(open(f'../fight/{n}.json'))[0];B=[]
            for f in g:v=np.array([q[:2] for q in f.values()])*[960,720];lo=v.min(0)-60;hi=v.max(0)+40;B.append([*lo,*(hi-lo)])
            G=clip(f'../fight/{n}.mp4');W,H=960,720
        FROM=int(__import__('os').environ.get('FROM',0));t=Tracker(B,W,H,net);o=[[] for _ in B];K=[[] for _ in B];t0=time.time();net.calls=0;m=0
        for f in G:
            m+=1
            for k,l in enumerate(t.step(cv2.cvtColor(f,cv2.COLOR_BGR2RGB))):
                if l:Z=np.stack([q['mask'] for q in l]).astype(np.float32);w=Z>=0;K[k].append(np.packbits((np.where(w,Z,0).sum(0)/np.maximum(w.sum(0),1))>.5))
                else:K[k].append(None)
                o[k].append([{**{a_:b_ for a_,b_ in q.items() if a_!='mask'},'Left':None,'Right':None} for q in l])
        pickle.dump(o,open(f'../fight/lk{n}.pkl','wb'));pickle.dump(K,open(f'../fight/lkm{n}.pkl','wb'));print(n,m,'frames',round(time.time()-t0),'s looks',round(net.calls/m/len(B),1),'lost',[sum(not x for x in q) for q in o],flush=True)
