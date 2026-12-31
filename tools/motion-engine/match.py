"""The last word on the camera: with the bodies finished, turn, place, zoom, roll and nod of the camera are settled again, frame by frame, so that what it sees is framed exactly like the film.
A close-up of the upper body stays a close-up of the upper body. The bodies themselves are not touched."""
import numpy as np
import space
JO=[('leftUpperArm',11,1.),('rightUpperArm',12,1.),('leftLowerArm',13,.7),('rightLowerArm',14,.7),('leftHand',15,.5),('rightHand',16,.5),('leftUpperLeg',23,1.),('rightUpperLeg',24,1.),('leftLowerLeg',25,.7),('rightLowerLeg',26,.7),('leftFoot',27,.7),('rightFoot',28,.7)]
# nose, ears and mouth on the finished head, in the head bone's own frame (metres), measured on wide shots. In a close-up the face tells the size: hips are out of the picture there and only guessed
FACE=[((0,),(0,.05,.14),.9),((7,8),(0,.08,.06),.9),((9,10),(0,.018,.125),.9)]
STEP=np.array([.018,.012,.012,.006,.12,20.])      # how much the correction may change from one frame to the next: turn, across, ahead, roll, zoom, nod
FREE=np.array([.8,.6,.18,.12,1.45,500.])        # and how large it may become at all
def project(cam,X,x):return space.project(dict(cam,go=dict(yaw=x[:,0],at=x[:,1:3],sim=x[:,3:])),X)
HIPS=2.
CLOSE=None   # per person and frame: how much of a close-up it is
def points(BD,px,state,conf,T):
    X,U,w,who=[],[],[],[]
    for k,(b,p,s,c) in enumerate(zip(BD,px,state,conf)):
        p,s,c=np.asarray(p,float)[:T],np.asarray(s)[:T],np.asarray(c,float)[:T]
        z=np.zeros(T) if CLOSE is None else np.pad(CLOSE[k],(0,max(0,T-len(CLOSE[k]))))[:T]   # the size of the body counts then, not the arms
        z=z*((s[:,11]==0)|(s[:,12]==0))*(c[:,[11,12]].max(1)>.4)
        for n,j,q in JO:X.append(b.at(n));U.append(p[:,j]);v=(s[:,j]==0)*np.clip((c[:,j]-.3)/.5,0,1)*q;w.append(np.maximum(v,HIPS*z) if j in(23,24) else v*(1-.85*z) if j in(13,14,15,16) else v*(1-z) if j>24 else v*(1+z));who.append(k)
        G=b.G[1:,b.ix['head']];h=b.at('head')
        for J,o,q in FACE:J=list(J);X.append(h+G@np.array(o));U.append(p[:,J].mean(1));w.append((s[:,J]==0).all(1)*np.clip((c[:,J].min(1)-.5)/.4,0,1)*q);who.append(k)
    return np.stack(X,1),np.stack(U,1),np.stack(w,1),np.array(who)
def aside(BD,px,state,conf,cam,fps,W,H):
    """The camera can only fit both people when they stand the right distance apart. Who is still left or right of himself in the film steps over, slowly, along the floor."""
    from rigid import soft
    T=len(BD[0].P)-1;X,U,w,who=points(BD,px,state,conf,T);r=space.project(cam,X)-U;RY=rays(cam,T);D=[]
    for k,b in enumerate(BD):
        q=who==k;v=w[:,q]*((U[:,q,0]>0)&(U[:,q,0]<W)&(U[:,q,1]>0)&(U[:,q,1]<H));n=v.sum(1);e=np.where(n>1.2,(v*r[:,q,0]).sum(1)/np.maximum(n,1e-6),0);d=np.zeros((T,3));m=space.project(cam,b.at('chest')[:,None])
        for t in range(T):c,M=RY[t];a,z=[M@np.array([m[t,0,0]+x,m[t,0,1],1.]) for x in(-.5,.5)];g=(z/np.linalg.norm(z)-a/np.linalg.norm(a))*np.linalg.norm(b.at('chest')[t]-c);d[t]=-g*e[t]*[1,0,1]
        g=np.clip(n/3,.05,1);k_=.35*fps;d=np.stack([soft(d[:,i]*g,k_)/np.maximum(soft(g,k_),1e-6) for i in range(3)],1);l=np.linalg.norm(d,axis=1,keepdims=True);b.shift(d*np.minimum(1,.3/np.maximum(l,1e-9)));D.append(float(l.mean()))
    return D
def frame(BD,px,state,conf,cam,fps,W,H):
    """BD bodies, px/state/conf per body (T,33,..). Returns the camera with its new path, and the misfit in picture heights before and after."""
    T=len(BD[0].P)-1;X,U,w,_=points(BD,px,state,conf,T)
    m=-.45*H;w=w*((U[...,0]>m)&(U[...,0]<W-m)&(U[...,1]>m)&(U[...,1]<H-m));g=cam.get('go')
    x0=np.c_[g['yaw'],g['at'],g['sim']] if g else np.zeros((T,6));ob=np.where(w.sum(1)>2.5)[0]
    if len(ob)>3:   # nobody to measure for a moment: the camera glides on from the last sight to the next instead of trusting a blurred background
        raw=x0.copy()
        for a,z in zip(ob,ob[1:]):
            if z-a>3:x0[a+1:z]=raw[a]+(raw[z]-raw[a])*((np.arange(a+1,z)-a)/(z-a))[:,None]
    x=x0.copy();k=30/fps;Q=np.diag(1/(STEP*k)**2);Z=np.diag(1/FREE**2)/fps;e=np.array([1e-4,1e-3,1e-3,1e-4,1e-4,.05]);s0=max(W,H)*.012;was=None;wide=1. if CLOSE is None else 1+2.5*np.max([np.pad(z,(0,max(0,T-len(z))))[:T] for z in CLOSE],0)[:,None]
    for it in range(10):
        r=project(cam,X,x)-U;d=np.linalg.norm(r,axis=2)
        if was is None:was=float((d*w).sum()/max(w.sum(),1e-9)/max(W,H))
        c=max(s0,1.2*np.median(d[w>.2]) if (w>.2).any() else s0);v=w/(1+(d/(c*wide))**2)**2/s0**2
        J=np.stack([(project(cam,X,x+np.eye(6)[i]*e[i])-U-r)/e[i] for i in range(6)],-1)   # T,n,2,6
        A=np.einsum('tn,tnai,tnaj->tij',v,J,J)+Z;b=np.einsum('tn,tnai,tna->ti',v,J,r)+(x-x0)@Z;D=x-x0;df=np.diff(D,axis=0)@Q;A[1:]+=Q;A[:-1]+=Q;b[1:]+=df;b[:-1]-=df
        # one long chain of frames, solved forwards and back
        C=np.zeros_like(A);y=np.zeros_like(b);C[0]=A[0];y[0]=b[0]
        for t in range(1,T):G=Q@np.linalg.inv(C[t-1]);C[t]=A[t]-G@Q;y[t]=b[t]+G@y[t-1]
        s=np.zeros_like(b);s[-1]=np.linalg.solve(C[-1],y[-1])
        for t in range(T-2,-1,-1):s[t]=np.linalg.solve(C[t],y[t]+Q@s[t+1])
        x=x-s
        if np.abs(s/FREE).max()<1e-3:break
    now=float((np.linalg.norm(project(cam,X,x)-U,axis=2)*w).sum()/max(w.sum(),1e-9)/max(W,H))
    if not np.isfinite(x).all() or now>was:return cam,was,was
    return dict(cam,go=dict(yaw=x[:,0],at=x[:,1:3],sim=x[:,3:],err=(g or {}).get('err',0.))),was,now
def rays(cam,T):
    """Where the camera stands and how to turn a picture point into a direction, per frame."""
    from down import cameras
    o=[]
    for P in cameras(cam,T):M=np.linalg.inv(P[:,:3]);o.append((-M@P[:,3],M))
    return o
MAX=np.radians(32);HOLD=.7
def mimic(BD,px,state,conf,cam,hits,fps):
    """Arms the film shows are turned until they lie on the film: shoulder, elbow and hand in line with the picture. Which side of the shoulder the elbow is on, nearer or further away, stays as it was."""
    from rigid import soft
    unit=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9);T=len(BD[0].P)-1;RY=rays(cam,T)
    def onto(c,M,u,base,L,old):   # the point on the line of sight u that is L away from base, on the same side as old
        d=unit(M@np.array([u[0],u[1],1.]));d=d if d@(old-c)>0 else -d;w=c-base;b=w@d;q=b*b-(w@w-L*L)
        if q<=0:p=c-d*b;return base+unit(p-base)*L   # the film shows it longer than it is: fully side on
        r=np.sqrt(q);a,z=c+d*(-b-r),c+d*(-b+r);return a if np.linalg.norm(a-old)<np.linalg.norm(z-old) else z
    for k,b in enumerate(BD):
        U=np.asarray(px[k],float)[:T];S=np.asarray(state[k])[:T];C=np.asarray(conf[k],float)[:T]
        for s,(js,je,jh) in(('left',(11,13,15)),('right',(12,14,16))):
            A,E,H=[b.at(s+n).copy() for n in('UpperArm','LowerArm','Hand')];pr=space.project(cam,np.stack([A,E,H],1));sure=lambda j:np.where(S[:,j]==0,np.clip((C[:,j]-.45)/.35,0,1),0);we=soft(np.minimum(sure(js),sure(je)),.1*fps);wh=soft(np.minimum(we,sure(jh)),.1*fps)
            for e in hits:   # a hand that lands keeps landing
                if e['a']==k and e['limb']==s+' hand' and e.get('ok'):q=np.exp(-.5*((np.arange(T)-e['t3'])/(.12*fps))**2);we=we*(1-q);wh=wh*(1-q)
            R1=np.zeros((T,3));R2=np.zeros((T,3))
            for t in range(T):
                if we[t]<.02 and wh[t]<.02:continue
                c,M=RY[t];off=pr[t,0]-U[t,js];off=off*min(1,60/(np.linalg.norm(off)+1e-9));l1,l2=np.linalg.norm(E[t]-A[t]),np.linalg.norm(H[t]-E[t]);ne=onto(c,M,U[t,je]+off,A[t],l1,E[t]);u,v=unit(E[t]-A[t]),unit(ne-A[t]);R1[t]=vec(u,v)*we[t]
                nh=onto(c,M,U[t,jh]+off,ne,l2,H[t]+(ne-E[t]));R2[t]=vec(unit(H[t]-E[t]),unit(nh-ne))*wh[t]
            for R in(R1,R2):n=np.linalg.norm(R,axis=1,keepdims=True);R*=np.minimum(1,MAX/np.maximum(n,1e-9));R[:]=np.stack([soft(R[:,i],.05*fps) for i in range(3)],1)*HOLD
            ia,ib,ic=[b.ix[s+n] for n in('UpperArm','LowerArm','Hand')];put=lambda t,i,Q:b.M.__setitem__((t+1,slice(b.col[i]+sum('pos' in z for z in b.J[i][3]),b.col[i]+sum('pos' in z for z in b.J[i][3])+3)),b.e(Q))
            for t in range(T):
                if np.abs(R1[t]).max()+np.abs(R2[t]).max()<1e-3:continue
                Ga=rod(R1[t])@b.G[t+1,ia];Gb=rod(R2[t])@b.G[t+1,ib];Gc=rod(R2[t])@b.G[t+1,ic];put(t,ia,b.G[t+1,b.J[ia][1]].T@Ga);put(t,ib,Ga.T@Gb);put(t,ic,Gb.T@Gc)
        b.fk()
def vec(u,v):
    x=np.cross(u,v);s=np.linalg.norm(x);return x/(s+1e-9)*np.arctan2(s,u@v)
def rod(r):
    a=np.linalg.norm(r)
    if a<1e-9:return np.eye(3)
    x,y,z=r/a;K=np.array([[0,-z,y],[z,0,-x],[-y,x,0]]);return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
