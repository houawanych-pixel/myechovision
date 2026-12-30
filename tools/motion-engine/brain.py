"""The movement brain: thousands of moments of real captured boxers and kickers. The film decides what it can see, how a limb lies across the picture. What a flat film cannot
show, whether a limb points at the camera or away from it, and where a hidden limb is, is decided by what real fighters do when the rest of the body is held like that."""
import numpy as np,os
from rigid import soft
unit=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
# bones: child, parent, which body frame it is measured in (0 hips, 1 chest)
BONES=[(13,11,1),(15,13,1),(14,12,1),(16,14,1),(25,23,0),(27,25,0),(26,24,0),(28,26,0)];CARRY={13:(15,17,19,21),14:(16,18,20,22),15:(17,19,21),16:(18,20,22),25:(27,29,31),26:(28,30,32),27:(29,31),28:(30,32)}
MIR=[2,3,0,1,6,7,4,5]
def frames(L,R,up):
    """Axes of hips or chest: left, up, front. All in x right, y down, z away."""
    s=unit(L-R);f=unit(np.cross(s,up));u=np.cross(f,s);return np.stack([s,u,f],-1)
def axes(w):
    """Hips stand upright in the room; the chest leans with the back."""
    v=np.array([0,-1.,0]);h=(w[:,23]-w[:,24])*[1,0,1];hip=frames(h,0*h,np.tile(v,(len(w),1)));back=(w[:,11]+w[:,12]-w[:,23]-w[:,24])/2;return hip,frames(w[:,11],w[:,12],unit(back))
def poses(w):
    """Directions of the eight limb bones in the body's own frames, and how the chest is turned and leaned over the hips."""
    H,C=axes(w);d=np.stack([unit(w[:,a]-w[:,b]) for a,b,_ in BONES],1);A=[H,C];o=np.stack([np.einsum('tji,tj->ti',A[f],d[:,i]) for i,(_,_,f) in enumerate(BONES)],1);tw=np.einsum('tji,tjk->tik',H,C);return o,np.concatenate([tw[:,:,0],tw[:,:,1]],1)
TRUST=np.array([1.,1.,1.,1.,.4,.4,.4,.4])   # how far depth follows the brain where the limb is seen: arms, then legs
def style(w):
    """0 to 1: does this move like a fighter? Hands held up in front of the chest for much of the time."""
    up=(w[:,[11,12],1].mean(1)+w[:,[23,24],1].mean(1))/2;h=((w[:,15,1]<up)&(w[:,16,1]<up)).mean();b=np.degrees(np.arccos(np.clip((unit(w[:,[13,14]]-w[:,[11,12]])*unit(w[:,[15,16]]-w[:,[13,14]])).sum(-1),-1,1)));g=(b>60).mean();return float(np.clip((h-.3)/.25,0,1)*np.clip((g-.35)/.2,0,1))
class Brain:
    def __init__(s,path=None,data=None):
        z=data if data is not None else np.load(path or os.path.join(os.path.dirname(os.path.abspath(__file__)),'fighters.npz'));s.d=np.asarray(z['d'],np.float32)/(127. if np.asarray(z['d']).dtype==np.int8 else 1.);s.t=np.asarray(z['t'],np.float32)/(127. if np.asarray(z['t']).dtype==np.int8 else 1.);s.d=unit(s.d).astype(np.float32);s.tag=np.asarray(z['tag'])
    def think(s,w,seen,fps,sxy=.35,sz=1.4,keep=60,strength=1.):
        """w: (T,33,3) limbs in the camera's own directions. seen: (T,8) 0..1 how well each bone was seen. Returns corrected w and how familiar each moment looks."""
        T=len(w);H,C=axes(w);A=np.stack([H if f==0 else C for _,_,f in BONES],1);q=np.stack([unit(w[:,a]-w[:,b]) for a,b,_ in BONES],1);_,tw=poses(w);out=np.zeros_like(q);fit=np.zeros(T);ax=np.sqrt(np.clip(seen,.02,1)/sxy**2);az=np.sqrt(np.clip(seen,.02,1)/sz**2);cand=[];cost=[]
        N=len(s.d);D=s.d.reshape(N*8,3);E=[]
        for t in range(T):
            g=np.einsum('bij,nbj->nbi',A[t].astype(np.float32),s.d);e=g-q[t][None];c=((e[...,0]**2+e[...,1]**2)*ax[t]**2+e[...,2]**2*az[t]**2).sum(1)+((s.t-tw[t])**2).sum(1)*4;i=np.argpartition(c,keep)[:keep];cand.append((i,g[i]));cost.append(c[i]);fit[t]=c[i].min()/8
        # a mind made up over time: neighbouring moments must be alike
        P=cost[0];B=[]
        for t in range(1,T):
            a,b=cand[t-1][1],cand[t][1];j=((a[:,None]-b[None])**2).sum((2,3))*6*(fps/30)**.5;x=P[:,None]+j;k=x.argmin(0);B.append(k);P=x.min(0)+cost[t]
        k=int(P.argmin());path=[k]
        for b in B[::-1]:k=int(b[k]);path.append(k)
        path=path[::-1];best=np.stack([cand[t][1][path[t]] for t in range(T)])
        # around that choice, the average of everything about as good
        for t in range(T):
            g=cand[t][1];z=cost[t]+((g-best[t])**2).sum((1,2))*4;p=np.exp(-.5*(z-z.min()));out[t]=np.einsum('n,nbi->bi',p/p.sum(),g)
        out=unit(np.stack([soft(out[:,b],.1*fps) for b in range(8)],1));s.fit=fit;return out,fit
def straighten(w,g,seen,trust,hid=None):
    """Lay the brain's answer over what was seen. Seen bones keep their picture direction exactly; only depth moves. Hidden bones follow the brain."""
    o=w.copy()
    for b,(c,p,_) in enumerate(BONES):
        d=w[:,c]-w[:,p];L=np.linalg.norm(d,axis=1);u=d/(L[:,None]+1e-9);k=trust[:,b];r=np.hypot(u[:,0],u[:,1]);zb=g[:,b,2];z=u[:,2]*(1-k)+zb*k;z=np.clip(z,-.99,.99);f=np.sqrt(np.maximum(1-z*z,0))/np.maximum(r,.12);f=np.clip(f,.6,1.5);v=unit(np.stack([u[:,0]*f,u[:,1]*f,z],1));h=((1-seen[:,b])*np.minimum(1,trust[:,b]*1.4) if hid is None else hid[:,b]*np.minimum(1,trust[:,b]/TRUST[b])*(1. if b<4 else .6))[:,None];v=unit(v*(1-h)+g[:,b]*h);new=o[:,p]+v*L[:,None];mv=new-o[:,c]
        for j in(c,*CARRY[c]):o[:,j]+=mv
    return o
def bent(a,b,c):return np.degrees(np.arccos(np.clip((unit(a-b)*unit(c-b)).sum(-1),-1,1)))   # 180 is a straight arm
def read(b,other,hits,me,fps):
    """What a trainer would say: which foot leads, how wide and how turned the stance is, and the name of every strike. b, other: finished bodies."""
    at=b.at;h=at('hips');T=len(h);g=soft((other.at('hips')-h)*[1,0,1],.4*fps) if other is not None else ((at('leftHand')+at('rightHand')-at('leftUpperArm')-at('rightUpperArm'))*[1,0,1]);g=unit(g);side=np.cross([0,1.,0],g)
    f=soft((at('leftFoot')-at('rightFoot'))*[1,0,1],.5*fps);ahead=(f*g).sum(1);lead=np.where(ahead>0,'left','right');sh=np.median(np.linalg.norm(at('leftUpperArm')-at('rightUpperArm'),axis=1));both=np.maximum(at('leftFoot')[:,1],at('rightFoot')[:,1])<.2
    for e in hits:
        if e['a']!=me:continue
        t=int(e['t3']);s,part=e['limb'].split();a=max(0,t-int(.4*fps));w=slice(a,min(T,t+max(2,int(.1*fps))));t0=max(0,a-int(.2*fps));L=lead[t0]
        if part=='hand':
            H=at(s+'Hand');el=bent(at(s+'UpperArm'),at(s+'LowerArm'),H);v=np.gradient(soft(H-at('chest'),.05*fps),axis=0)*fps;sp=np.linalg.norm(v[w],axis=1);k=a+int(sp.argmax());u=unit(v[k]);fwd,lat,up=u@g[k],abs(u@side[k]),u[1];x=el[w].max();fa=unit(H[t]-at(s+'LowerArm')[t])
            name='uppercut' if up>.7 and x<115 and fa[1]>.7 else 'hook' if x<125 and (lat>.5 or abs(fa@side[t])>.65) else 'jab' if s==L else 'cross'
            e['name']=name if name in('jab','cross') else ('lead ' if s==L else 'rear ')+name
        elif part=='knee':e['name']='knee'
        else:
            hl=unit((at(s+'UpperLeg')-at(('right' if s=='left' else 'left')+'UpperLeg'))*[1,0,1]);fd=unit((at(s+'Foot')-at(s+'UpperLeg'))*[1,0,1]);k=max(a,t-int(.07*fps));an=np.degrees(np.arccos(np.clip((hl[k:t+1]*fd[k:t+1]).sum(1),-1,1))).min();low=at(s+'Foot')[t,1]<.55*h[t,1]
            kn=bent(at(s+'UpperLeg'),at(s+'LowerLeg'),at(s+'Foot'))[a:t+1];e['name']=('low kick' if low and an<70 else 'round kick' if an<70 else 'front kick')
        e['with']='lead' if s==L else 'rear'
    q=both;n=max(1,q.sum());wd=np.median(np.linalg.norm(at('leftFoot')-at('rightFoot'),axis=1)[q])/sh if q.any() else 0;turn=lambda l,r:float(np.median(np.degrees(np.arccos(np.clip(np.abs((unit((at(l)-at(r))*[1,0,1])*g).sum(1)),0,1)))[q])) if q.any() else 0.
    up=(at('leftHand')[:,1]+at('rightHand')[:,1])/2;k=float((lead[q]=='left').mean()) if q.any() else .5
    return dict(lead='left' if k>.5 else 'right',lead_sure=round(max(k,1-k),2),stance='orthodox' if k>.65 else 'southpaw' if k<.35 else 'switching',width=round(float(wd),2),bladed=round(90-turn('leftUpperArm','rightUpperArm')),hips=round(90-turn('leftUpperLeg','rightUpperLeg')),guard=round(float((up>at('chest')[:,1]+.02).mean()),2))
