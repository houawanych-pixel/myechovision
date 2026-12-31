"""Kicks land where kicks land. A round kick with the right leg comes round from the kicker's right and meets the outside of the other one's near leg or side; it never passes through the leg to the inside.
Seen from the side a flat film cannot tell the two apart, so the arc decides. And whoever is hit gives a little: the hip jerks away from the kick, the knee softens, the feet stay where they stand."""
import numpy as np
from rigid import soft
U=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9);R_FOOT,R_SHIN=.05,.05
SEGS=lambda s:[(s+'UpperLeg',s+'LowerLeg',.08),(s+'LowerLeg',s+'Foot',.055),('hips','chest',.13)]
def round_kick(e):return 'foot' in e['limb'] and str(e.get('name','')) in('round kick','low kick','high kick','kick') or 'foot' in e['limb'] and 'name' not in e
def way(A,B,s,t,w):
    """Line from kicker to target on the floor, and the side the kick comes from."""
    a,b=np.median(A.at('hips')[w],0),np.median(B.at('hips')[w],0);d=U((b-a)*[1,0,1]);r=np.cross(d,[0,1.,0]);return d,(r if s=='right' else -r)
def outer(A,B,e,fps):
    """How far foot and shin must go outwards, per frame, so the kick passes on the outside."""
    T=len(A.P)-1;t=e['t3'];s=e['limb'].split()[0];n0,n1=int(.36*fps),int(.36*fps);W=np.arange(max(0,t-n0),min(T,t+n1+1));d,o=way(A,B,s,t,slice(max(0,t-3),t+4))
    # her own foot tells whether it really comes round from that side: hips turned, foot outside of the straight line before it lands
    near='left' if (np.median((B.at('leftUpperLeg')-B.at('rightUpperLeg'))[W],0)@o)>0 else 'right';F,K=A.at(s+'Foot')[W],A.at(s+'LowerLeg')[W];need=np.zeros(len(W))
    for a,b,r in SEGS(near):
        P,Q=B.at(a)[W],B.at(b)[W]
        for k,rr in((1.,R_FOOT),(.7,R_SHIN),(.4,R_SHIN)):
            x=K+(F-K)*k;y=(x[:,1]-Q[:,1])/np.where(np.abs(P[:,1]-Q[:,1])>.05,P[:,1]-Q[:,1],.05);lv=np.clip(1-np.maximum(np.maximum(-y,y-1),0)/.18,0,1);c=Q+(P-Q)*np.clip(y,0,1)[:,None]
            f=(x-c)@d;g=(x-c)@o;h=np.clip((f+r+rr+.16)/.16,0,1);h=h*h*(3-2*h);need=np.maximum(need,np.maximum(0,(r+rr)*1.02-g)*h*lv/np.maximum(k,.5))
    return W,need,o,near
def blind(cam,A,s,t,o):
    """1 when in and out of the kick lies along the line of sight, so the film cannot show it; 0 when the film sees it plainly and is right."""
    if cam is None:return 1.
    from match import rays
    c,_=rays(cam,len(A.P)-1)[t];v=U((A.at(s+'Foot')[t]-c)*[1,0,1]);return float(np.clip((abs(v@o)-.55)/.3,0,1))
def land(BD,E,fps,cam=None):
    done=[]
    for e in E:
        if not(e.get('ok') or e.get('sure') in('confirmed','probable','uncertain')) or not round_kick(e):continue
        A,B=BD[e['a']],BD[e['b']];s=e['limb'].split()[0];W,need,o,near=outer(A,B,e,fps)
        bl=blind(cam,A,s,e['t3'],o)
        if need.max()*bl<.01:continue
        for it in range(3 if bl>.9 else 1):
            q=np.pad(need,1,mode='edge');q=np.array([q[i:i+3].max() for i in range(len(need))]);q=np.minimum(np.convolve(np.pad(q,1,mode='edge'),np.ones(3)/3,'valid'),.42)
            ez=np.clip(np.minimum(np.arange(len(W))+1,len(W)-np.arange(len(W)))/(.1*fps),0,1);q=q*ez*bl
            for i,t in enumerate(W):
                if q[i]>.003:swing(A,s,t,o*q[i])
            A.fk();W,need,o,near=outer(A,B,e,fps)
            if need.max()<.012:break
        if e.get('ok') and bl>.5:   # and it does touch: no air between shin and leg when it lands
            import space
            g,_=space.gap_to(A,e['limb'],B,e['part']);t=e['t3'];k=int(np.argmin(g[max(0,t-3):t+4]))+max(0,t-3);air=float(np.clip(g[k]-.01,0,.25))
            if air>.01:
                r=max(2,int(.12*fps))
                for i in range(max(0,k-r),min(T_(A),k+r+1)):swing(A,s,i,-o*air*(.5+.5*np.cos(np.pi*(i-k)/(r+1))))
                A.fk();W,need,o,near=outer(A,B,e,fps)
                for i,t_ in enumerate(W):
                    if need[i]>.02:swing(A,s,t_,o*(need[i]-.01))
                A.fk()
            e['gap']=float(space.gap_to(A,e['limb'],B,e['part'])[0][max(0,t-3):t+4].min())
        e['side']='outside '+near;done.append((int(e['t3']),round(float(need.max()),3)))
    return done
def T_(b):return len(b.P)-1
def swing(b,s,t,d):
    """The whole leg swings out from the hip: the foot goes by d, the knee by its share, bone lengths stay."""
    from match import vec,rod
    ia,ib,ic=[b.ix[s+n] for n in('UpperLeg','LowerLeg','Foot')];H,K,F=[b.P[t+1,i] for i in(ia,ib,ic)];g=F+d/b.u;l=np.linalg.norm(F-H);v=U(g-H);Rm=rod(vec(U(F-H),v))
    for i in(ia,ib,ic):b.G[t+1,i]=Rm@b.G[t+1,i]
    for i in(ia,):
        p=b.J[i][1];q=b.col[i]+sum('pos' in z for z in b.J[i][3]);b.M[t+1,q:q+3]=b.e(b.G[t+1,p].T@b.G[t+1,i])
    b.fk([t+1])
GIVE=1.
def give(BD,E,fps):
    """The jolt of a kick that lands: hips away from it, a touch of turn, back within a third of a second. Planted feet do not move."""
    T=len(BD[0].P)-1;out=[]
    for e in E:
        if 'foot' not in e['limb'] and 'knee' not in e['limb'] or not e.get('ok') or e.get('sure')=='uncertain':continue
        A,B=BD[e['a']],BD[e['b']];s=e['limb'].split()[0];t=e['t3'];v=np.asarray(B.at('chest')-B.at('hips'))[t]
        if v[1]/np.linalg.norm(v)<.7:continue
        d,o=way(A,B,s,t,slice(max(0,t-3),t+4));w=U(-o*(.9 if round_kick(e) else .25)+d*(.35 if round_kick(e) else 1.));sp=float(e.get('speed3') or 0);sp=max(sp,.6*float(e.get('speed') or 0));m=GIVE*np.clip(.012+.007*sp,.018,.045)*(1. if any(k in e['part'] for k in('thigh','shin','chest','belly','hip')) else .55)
        x=(np.arange(T)-t+1)/fps;h=np.where(x>0,(x/.07)*np.exp(1-x/.07),0.);h=np.where(x>.45,0,h)   # up in two frames, gone in ten
        L={k:B.at(k+'Foot').copy() for k in('left','right')};B.shift(h[:,None]*m*w)
        for k in('left','right'):
            for i in np.where(h>.03)[0]:
                if L[k][i,1]<.2:B.reach(k+' foot',i,L[k][i]-B.at(k+'Foot')[i])
        out.append((int(t),round(float(m),3)))
    return out
