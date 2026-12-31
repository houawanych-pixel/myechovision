"""One shared room for everybody. One camera, one floor, and each person's real place in it, in metres: x to the right, y up, z towards the camera."""
import numpy as np,stage
from rigid import soft,runs
BODY=[11,12,13,14,15,16,23,24,25,26,27,28];FOOT=((27,29,31),(28,30,32));LEGSUM=((23,25),(25,27))
def size_of(Q):
    """Thigh + shin + trunk of a connected rig, in the tracker's own units."""
    l=lambda a,b:np.median(np.linalg.norm(Q[:,a]-Q[:,b],axis=1));tr=np.median(np.linalg.norm((Q[:,11]+Q[:,12]-Q[:,23]-Q[:,24])/2,axis=1));return l(23,25)+l(25,27)+tr
def steer(Q,px,f,cx):
    """The tracker reads every person as if the camera pointed straight at them. Someone at the side of the picture is really seen at an angle."""
    a=soft(np.arctan2(px[:,[11,12,23,24],0].mean(1)-cx,f),9);c,s=np.cos(a),np.sin(a);O=Q.copy();O[...,0]=Q[...,0]*c[:,None]+Q[...,2]*s[:,None];O[...,2]=-Q[...,0]*s[:,None]+Q[...,2]*c[:,None];return O
def place(X,px,w,f,cx,cy):
    """Where the body must stand so that it lines up with its picture. Linear, frame by frame, doubtful joints count less."""
    T=len(X);O=np.zeros((T,3))
    for t in range(T):
        ww=w[t].copy();u,v=px[t,BODY,0]-cx,px[t,BODY,1]-cy;x,y,z=X[t,BODY].T
        for _ in range(4):
            A=np.zeros((2*len(BODY),3));A[::2,0]=f;A[::2,2]=-u;A[1::2,1]=f;A[1::2,2]=-v;b=np.empty(2*len(BODY));b[::2]=u*z-f*x;b[1::2]=v*z-f*y;W=np.repeat(np.sqrt(ww),2)
            q=np.linalg.lstsq(A*W[:,None],b*W,rcond=None)[0];e=np.hypot(f*(x+q[0])/(z+q[2])-u,f*(y+q[1])/(z+q[2])-v);m=np.median(e[ww>0]) if (ww>0).any() else 1;ww=w[t]/(1+(e/(2*m+1e-6))**2)
        O[t]=q
    return O
def standing(Q,px,st,fps,size,go=None,cam=None):
    """Per foot: is it on the floor? Low, still in the picture, and seen."""
    T=len(Q);r=[]
    for a,h,t_ in FOOT:
        p=soft(px[:,[a,h,t_]].mean(1),.1*fps);v=np.linalg.norm(np.gradient(p,axis=0) if go is None else stage.still(p,go,cam),axis=1)*fps/size;r.append((v<.35)&(st[:,a]==0))
    ay=np.stack([px[:,27,1],px[:,28,1]],1);low=ay.max(1);r=np.stack(r,1)&(ay>low[:,None]-.05*size);return r
SOB,SAC,SAN,SVE=.15,5.,.05,1.6   # metres of doubt in one depth reading, m/s2 and m/s a body may do, metres a planted foot may seem to move
def anchored(z,w,X,on,fps,drift=None):
    """Depth of a body over the whole clip at once. Readings from the picture count by how much of the body was seen; a planted foot is an anchor: its place on the floor
    is one unknown number for as long as it stands there, and the body moves around it. Readings that no body could follow lose their say."""
    T=len(z);A=[];K=[(i,a,b) for i in range(2) for a,b in runs(on[:,i]) if b-a>=max(4,.13*fps)];n=T+len(K)
    if T<5:return z
    N=np.zeros((n,n));ac=1/(SAC/fps**2)**2/6;ve=1/(SVE/fps)**2/6
    D2=np.diff(np.eye(T),2,axis=0);D1=np.diff(np.eye(T),axis=0);N[:T,:T]=ac*D2.T@D2+ve*D1.T@D1;g=np.zeros(n)
    for q,(i,a,b) in enumerate(K):
        c=1/SAN**2/3;off=X[:,FOOT[i][0],2]-(0 if drift is None else drift(i,a,b))
        for t in range(a,b):N[t,t]+=c;N[T+q,T+q]+=c;N[t,T+q]-=c;N[T+q,t]-=c;g[t]-=c*off[t];g[T+q]+=c*off[t]
    r=np.ones(T);corr=max(1.,.2*fps);x=z
    for _ in range(8):
        o=w*r/SOB**2/corr;M=N.copy();M[np.arange(T),np.arange(T)]+=o;h=g.copy();h[:T]+=o*z;M[np.arange(n),np.arange(n)]+=1e-9;x=np.linalg.solve(M,h)[:T];r=1/(1+((z-x)/.18)**2)
    return x
def room(P,W,H,fps,fov=48.,track=None):
    """The room as the camera sees it; and when spots in the room were followed, the camera's own movement taken out."""
    cam=view(P,W,H,fps,fov)
    if not track or len(track)!=len(P[0]['px']):return cam
    st=stage.solve(track,cam,float(np.median(np.concatenate([p['cam'][:,[23,24],2].ravel() for p in P]))),fps)
    if st is None:return cam
    for p in P:p['film']=p['px'];p['px']=stage.calm(p['px'],st['sim'][:,None],cam)
    first=cam;cam=view(P,W,H,fps,fov,st,first);cam['go']=st;cam['mid']=[0,0,0]
    for p in P:
        Y=p['world'];Y=np.stack([Y[...,0],Y[...,1],-Y[...,2]],-1);X=stage.room(Y,st);p['steadypx']=stage.flat(X,cam)+(p['px']-stage.flat(Y,cam));p['world']=np.stack([X[...,0],X[...,1],-X[...,2]],-1)
    mid=np.mean([p['world'][:,[23,24]].mean((0,1)) for p in P],0);mid[1]=0
    for p in P:p['world']=p['world']-mid
    cam['mid']=mid.tolist();return cam
def view(P,W,H,fps,fov=48.,go=None,first=None):
    """P: list of dicts px (T,33,2), Q (T,33,3) connected rig, state, size. Fills in root (T,3) for each and returns the camera."""
    f=.5*H/np.tan(np.radians(fov)/2) if H>=W else .5*W/np.tan(np.radians(max(fov,55.))/2);cx,cy=W/2,H/2;lean=[]
    for p in P:
        p['k']=1.24/size_of(p['Q']);X=steer(p['Q']*p['k'],p['px'],f,cx);p['X']=X;w=np.where(p['state'][:,BODY]==0,1.,.03);p['T']=place(X,p['px'],w,f,cx,cy)
        p['on']=standing(p['Q'],p['px'],p['state'],fps,p['size'],go,first);v=(X[:,11]+X[:,12])/2-(X[:,27]+X[:,28])/2;up=p['on'].any(1)&(v[:,1]<-.9);p['up']=up
        if up.sum()>5:lean+=list(np.arctan2(v[up,2],-v[up,1]))
    th0=float(np.clip(np.median(lean)+.07,-.15,.6)) if lean else .1   # fighters lean in by about 4 degrees
    # the floor: one flat plane under every planted foot. Tilt stays near what the standing bodies say; body sizes may differ a little
    G=[]
    for k,p in enumerate(P):
        for i,(a,h,t_) in enumerate(FOOT):
            for t in np.where(p['on'][:,i])[0]:G.append((k,*((p['X'][t,a]+p['T'][t])),*((p['px'][t,a]-[cx,cy])/f)))
    G=np.array(G);n=len(P);best=None
    if len(G)>8:
        for th in np.linspace(-.1,.65,76):
            d=G[:,2]*np.cos(th)+G[:,3]*np.sin(th)
            m=np.array([np.median(d[G[:,0]==k]) if (G[:,0]==k).any() else np.nan for k in range(n)]);h=np.nanmedian(m) if n>1 else m[0]
            s=np.where(np.isnan(m),1,np.clip(h/m,.86,1.16));s=s/np.exp(np.log(s).mean());e=d*s[G[:,0].astype(int)]-h
            c=np.median(np.abs(e))**2/.03**2+((th-th0)/.1)**2+(np.log(s)**2).sum()/.035**2
            if best is None or c<best[0]:best=(c,th,h,s)
        _,th,h,s=best
    else:th,h,s=th0,float(np.median([np.percentile((p['X'][:,[27,28]]+p['T'][:,None])[...,1],80) for p in P])),np.ones(n)
    ct,sn=np.cos(th),np.sin(th);h=h if h>.2 else 1.2
    def drift(i,a,b):   # how much nearer or further a foot that stands still gets because the camera itself moves
        lens=dict(f=f,cx=cx,cy=cy,tilt=th,h=h);q=stage.room(stage.level(p['px'][:,FOOT[i][0]],lens)[:,None],go)[:,0];spot=np.median(q[a:b],0);Y=stage.back(np.repeat(spot[None,None],len(q),0),go)[:,0];return Y[:,2]*ct-np.median(Y[a:b,2])*ct
    for k,p in enumerate(P):
        X=p['X']*s[k];T=p['T']*s[k];tz=T[:,2].copy();wt=np.where((p['state'][:,BODY]==0).sum(1)>5,1.,.1)
        # a planted foot tells the distance best: its picture height is a spot on the floor
        num,den=tz*wt,wt.copy()
        for i,(a,_,_) in enumerate(FOOT):
            v=(p['px'][:,a,1]-cy)/f;z=(h-.0)/np.maximum(v*ct+sn,1e-3)-X[:,a,2];g=p['on'][:,i]&(np.abs(z-tz)<.9);num=num+np.where(g,3*z,0);den=den+np.where(g,3.,0)
        seen=(p['state'][:,BODY]==0).mean(1);z=anchored(num/den,den*np.clip((seen-.25)/.6,.02,1)**2,X,p['on'],fps,drift if go else None)
        vis=np.where(p['state'][:,[11,12,23,24]]<2,1.,.05);q=p['px'][:,[11,12,23,24]];Z=X[:,[11,12,23,24],2]+z[:,None];x=((q[...,0]-cx)/f*Z-X[:,[11,12,23,24],0])*vis;y=((q[...,1]-cy)/f*Z-X[:,[11,12,23,24],1])*vis
        c=np.stack([x.sum(1)/vis.sum(1),y.sum(1)/vis.sum(1),z],1);J=X+c[:,None]   # joints in camera space
        Yw=h-(J[...,1]*ct+J[...,2]*sn);Zw=J[...,2]*ct-J[...,1]*sn;p['world']=np.stack([J[...,0],Yw,-Zw],-1);p['scale']=float(s[k]*p['k']);p['metres']=float(1.70*s[k]);p['cam']=J
    h+=.085   # the fit used ankles; the floor is a little lower
    for p in P:p['world'][...,1]+=.085
    if go:return dict(f=float(f),cx=cx,cy=cy,tilt=float(th),h=float(h),mid=[0,0,0],scale=[float(x) for x in s])
    mid=np.mean([p['world'][:,[23,24]].mean((0,1)) for p in P],0);mid[1]=0
    for p in P:p['world']=p['world']-mid
    return dict(f=float(f),cx=cx,cy=cy,tilt=float(th),h=float(h),mid=mid.tolist(),scale=[float(x) for x in s])
CHAIN=[((23,25,27),(29,31)),((24,26,28),(30,32)),((11,13,15),(17,19,21)),((12,14,16),(18,20,22))]
def lift(W,p,cam,fps):
    """How far an arm or leg points at the camera: the tracker's guess, cross-checked with its length. A thigh that looks half as long as it is must point towards or away from us.
    W: arrays (T,33,3) to correct in the same way, bone lengths stay."""
    J=p['cam'];px=p['px'];st=p['state'];un=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9);O=[w.copy() for w in W]
    for (a,b,c),far in CHAIN:
        for i,j in((a,b),(b,c)):
            v=J[:,j]-J[:,i];ok=(st[:,i]==0)&(st[:,j]==0)
            if ok.sum()<4:
                for w,o in zip(W,O):o[:,j]=o[:,i]+w[:,j]-w[:,i]
                continue
            L=np.median(np.linalg.norm(v[ok],axis=1));d=(px[:,j]-px[:,i])/cam['f']*J[:,i,2:3]+(px[:,j]-[cam['cx'],cam['cy']])/cam['f']*v[:,2:3];r=np.minimum(np.linalg.norm(d,axis=1)/max(L,1e-6),1);m=un(v)[:,2];l=np.sqrt(1-r*r)*np.tanh(m/.1);dz=soft(np.where(ok,.5*(l-m),0),.1*fps)
            for w,o in zip(W,O):
                q=w[:,j]-w[:,i];n=np.linalg.norm(q,axis=1);u=q/(n[:,None]+1e-9);z=np.clip(u[:,2]+dz,-.985,.985);s=np.sqrt((1-z*z)/np.maximum(1-u[:,2]**2,1e-4));s=np.minimum(s,6);u=un(np.stack([u[:,0]*s,u[:,1]*s,z],1));o[:,j]=o[:,i]+u*n[:,None]
        for w,o in zip(W,O):
            for f in far:o[:,f]=o[:,c]+w[:,f]-w[:,c]
    return O
def project(cam,X):
    """Shared room back to picture points."""
    X=np.asarray(X)+cam['mid']
    if cam.get('go'):Y=stage.back(np.stack([X[...,0],X[...,1],-X[...,2]],-1),cam['go']);return stage.bend(stage.flat(Y,cam),cam['go']['sim'][(slice(None),)+(None,)*(Y.ndim-2)],cam)
    ct,sn=np.cos(cam['tilt']),np.sin(cam['tilt']);d=cam['h']-X[...,1];z=-X[...,2];y=d*ct-z*sn;zc=d*sn+z*ct;zc=np.maximum(zc,.05);return np.stack([cam['f']*X[...,0]/zc+cam['cx'],cam['f']*y/zc+cam['cy']],-1)

# ---- bodies as bones with thickness, in metres
SEG=[('head','head',.105,'head'),('chest','neck',.12,'chest'),('spine','chest',.135,'chest'),('hips','spine',.135,'belly'),
 ('leftUpperArm','leftLowerArm',.05,'left arm'),('rightUpperArm','rightLowerArm',.05,'right arm'),('leftLowerArm','leftHand',.042,'left forearm'),('rightLowerArm','rightHand',.042,'right forearm'),
 ('leftUpperLeg','leftLowerLeg',.08,'left thigh'),('rightUpperLeg','rightLowerLeg',.08,'right thigh'),('leftLowerLeg','leftFoot',.055,'left shin'),('rightLowerLeg','rightFoot',.055,'right shin')]
LIMB={'left hand':('leftUpperArm','leftLowerArm','leftHand',.055,(11,13,15)),'right hand':('rightUpperArm','rightLowerArm','rightHand',.055,(12,14,16)),
 'left foot':('leftUpperLeg','leftLowerLeg','leftFoot',.06,(23,25,27)),'right foot':('rightUpperLeg','rightLowerLeg','rightFoot',.06,(24,26,28))}
# what the same parts look like in the picture: pairs of tracked points and a half width in metres
PIC=[((7,8),(0,0),.13,'head'),((11,12),(23,24),.17,'chest'),((11,11),(13,13),.05,'left arm'),((12,12),(14,14),.05,'right arm'),((13,13),(15,15),.05,'left forearm'),((14,14),(16,16),.05,'right forearm'),
 ((23,23),(25,25),.08,'left thigh'),((24,24),(26,26),.08,'right thigh'),((25,25),(27,27),.055,'left shin'),((26,26),(28,28),.055,'right shin')]
def near(p,a,b):
    """Closest point on a bone (T,3) to p (T,3)."""
    d=b-a;k=np.clip(((p-a)*d).sum(-1)/np.maximum((d*d).sum(-1),1e-9),0,1);return a+d*k[...,None]
class Body:
    """A solved person that can still be adjusted: joint turns in, joint places out."""
    def __init__(s,J,M,unit):
        from legs import euler_yxz,between
        s.J=J;s.M=M;s.u=unit;s.e=euler_yxz;s.b=between;s.ix={j[0]:i for i,j in enumerate(J) if j[0]!='Site'};s.col={};k=0
        for i,j in enumerate(J):s.col[i]=k;k+=len(j[3])
        s.fk()
    def turns(s,i,rows):
        from engine import rot
        ch=s.J[i][3];q=s.col[i];R=np.tile(np.eye(3),(len(rows),1,1))
        for a,c in enumerate(ch):
            if 'pos' in c:continue
            v=np.radians(s.M[rows,q+a]);co,si=np.cos(v),np.sin(v);o,z=np.ones_like(v),np.zeros_like(v)
            m={'X':[[o,z,z],[z,co,-si],[z,si,co]],'Y':[[co,z,si],[z,o,z],[-si,z,co]],'Z':[[co,-si,z],[si,co,z],[z,z,o]]}[c[0]];R=R@np.moveaxis(np.array(m),2,0)
        return R
    def fk(s,rows=None):
        T,n=len(s.M),len(s.J);all_=rows is None;rows=np.arange(T) if all_ else np.asarray(rows)
        if all_:s.G=np.zeros((T,n,3,3));s.P=np.zeros((T,n,3))
        for i,(nm,p,o,ch) in enumerate(s.J):
            r=s.turns(i,rows)
            if p<0:s.G[rows,i]=r;s.P[rows,i]=s.M[rows,s.col[i]:s.col[i]+3]
            else:s.G[rows,i]=s.G[rows,p]@r;s.P[rows,i]=s.P[rows,p]+np.einsum('tij,j->ti',s.G[rows,p],o)
    def at(s,name):return s.P[1:,s.ix[name]]*s.u
    def shift(s,d):s.M[1:,:3]+=d/s.u;s.P[1:]+=d[:,None]/s.u
    def reach(s,limb,t,d,up=0.):
        """Move a hand or foot by d metres in frame t; elbow or knee gives, bone lengths stay, the hand or foot keeps its angle."""
        a,b,c=[s.ix[x] for x in LIMB[limb][:3]];t=t+1;A,B,C=s.P[t,a],s.P[t,b],s.P[t,c];g=C+d/s.u;l1,l2=np.linalg.norm(B-A),np.linalg.norm(C-B);v=g-A;D=np.clip(np.linalg.norm(v),abs(l1-l2)*1.05,(l1+l2)*.998);u=v/(np.linalg.norm(v)+1e-9)
        po=(B-A)-u*((B-A)@u);n=np.linalg.norm(po)
        if up>0:   # lying on the back: knees point at the ceiling, never into the floor
            y=np.array([0,1.,0])-u*u[1];po=po/(n+1e-9)*(1-up)+y*(up+.0);po-=u*(po@u);n=np.linalg.norm(po)
        if n<1e-3*l1:return
        x=(l1*l1-l2*l2+D*D)/(2*D);nb=A+u*x+po/n*np.sqrt(max(0,l1*l1-x*x));nc=A+u*D;Ga=s.b(B-A,nb-A)@s.G[t,a];Gb=s.b(C-B,nc-nb)@s.G[t,b];Gc=s.G[t,c]
        for i,R in((a,s.G[t,s.J[a][1]].T@Ga),(b,Ga.T@Gb),(c,Gb.T@Gc)):
            q=s.col[i]+sum('pos' in z for z in s.J[i][3]);s.M[t,q:q+3]=s.e(R)
        s.fk([t])
def gaps(A,limb,B):
    """Distance from a hand or foot to every part of the other body, surface to surface, and the direction to go to touch it."""
    nm_,r=tip_of(limb);p=A.at(nm_);o=[]
    for a,b,w,nm in SEG:
        x,y=B.at(a),B.at(b)
        if a=='head':x=x+[0,.05,0];y=x+[0,.06,0]
        q=near(p,x,y);d=q-p;l=np.linalg.norm(d,axis=1);o.append((nm,l-w-r,d/(l[:,None]+1e-9)))
    return o
def touches(P,cam,fps):
    """Read the hits from the picture. A hand or foot counts as a hit when it closes in on the other body, is on it in the picture, and stops or turns back there.
    One that only passes in front of or behind the body does not."""
    E=[];T=len(P[0]['px'])
    for i,A in enumerate(P):
        for j,B in enumerate(P):
            if i==j:continue
            pm=np.maximum(cam['f']/np.maximum((A['cam'][:,[23,24],2].mean(1)+B['cam'][:,[23,24],2].mean(1))/2,.5),1.)   # pixels in a metre
            for limb,rad,h,e in[(l,v[3],v[4][0],v[4][2]) for l,v in LIMB.items()]+[(l,v[2],*v[3]) for l,v in KNEE.items()]:
                far=31 if e==27 else 32 if e==28 else e;leg=e>22;tip=(A['px'][:,e]+A['px'][:,far])/2;seen=(soft((A['state'][:,e]==0).astype(float),.4*fps)>.3)&(A['state'][:,e]<2)&(A['state'][:,h]<2);D=[]
                for (a,b),(c,d),w,nm in PIC:
                    x,y=(B['px'][:,a]+B['px'][:,b])/2,(B['px'][:,c]+B['px'][:,d])/2;q=near(tip,x,y);D.append(np.linalg.norm(q-tip,axis=1)/pm-w-rad*.6)
                D=np.array(D);best=D.argmin(0);d=soft(D.min(0),.1*fps);mid=B['px'][:,[11,12,23,24]].mean(1);rel=(tip-mid)/pm[:,None];own=(tip-A['px'][:,[11,12,23,24]].mean(1))/pm[:,None]
                v=np.gradient(soft(own,.08*fps),axis=0)*fps;to=mid-A['px'][:,[11,12,23,24]].mean(1);to=to/(np.linalg.norm(to,axis=1,keepdims=True)+1e-9);go=(v*to).sum(1);n=max(2,int((.45 if leg else .22)*fps));m=max(2,int(.14*fps));lift=(np.maximum(A['px'][:,27,1],A['px'][:,28,1])-tip[:,1])/pm
                floor_=.3 if e in(27,28) else .52 if leg else -9
                if e in(25,26):seen=seen&((A['px'][:,e,1]-A['px'][:,e-2,1])/pm<.2)   # a knee only strikes when it is up near the hip
                for s_,z in runs((d<(.13 if leg else .07))&seen&(lift>floor_)):
                    for t in range(s_,z):
                        lo,hi=max(0,t-n),min(T,t+m+1);out=(own*to).sum(1)
                        if out[t]<out[max(0,t-m):hi].max()-1e-6 or t==T-1:continue   # the moment the arm or leg is out the furthest
                        after=min(T,t+n+1);came=go[lo:t+1].max()>(1.0 if e in(25,26) else 1.3) and go[t:hi].min()<.35;left=t<n and -go[t:after].min()>1.8
                        if (came or left) and hi-t>1:E.append(dict(a=i,b=j,limb=limb,t=int(t),part=PIC[best[t]][3],speed=float(max(go[lo:t+1].max(),-go[t:after].min() if left else 0)),d2=float(d[t])))
    E.sort(key=lambda q:-q['speed']);keep=[]
    for q in E:
        if all(q['a']!=k['a'] or q['limb']!=k['limb'] or abs(q['t']-k['t'])>(.55 if 'foot' in q['limb'] or 'knee' in q['limb'] else .3)*fps for k in keep):keep.append(q)
    keep=[q for q in keep if 'knee' not in q['limb'] or not any(k['a']==q['a'] and 'foot' in k['limb'] and abs(k['t']-q['t'])<.7*fps for k in keep)]
    return sorted(keep,key=lambda q:q['t'])
KNEE={'left knee':('leftUpperLeg','leftLowerLeg',.07,(23,25)),'right knee':('rightUpperLeg','rightLowerLeg',.07,(24,26))}
tip_of=lambda limb:(LIMB[limb][2],LIMB[limb][3]) if limb in LIMB else (KNEE[limb][1],KNEE[limb][2])
PARTS={'chest':('chest','belly'),'head':('head',)}
def gap_to(A,limb,B,part):
    want=PARTS.get(part,(part,));g=[q for q in gaps(A,limb,B) if q[0] in want];d=np.array([q[1] for q in g]);k=d.argmin(0);t=np.arange(d.shape[1]);return d[k,t],np.stack([q[2] for q in g])[k,t]
def inside(A,B):
    """How deep any bone of A sits in B, per frame: worst depth and the way out for A, flat along the floor."""
    T=len(A.P)-1;w=np.zeros(T);o=np.zeros((T,3));at=np.zeros((T,3))
    for a,b,r,_ in SEG:
        for k in(0,.25,.5,.75,1):
            p=A.at(a)*(1-k)+A.at(b)*k
            for c,d,s,_ in SEG:
                q=near(p,B.at(c),B.at(d));v=p-q;l=np.linalg.norm(v,axis=1);g=r+s-l;m=g>w;w=np.where(m,g,w);o[m]=(v/(l[:,None]+1e-9))[m];at[m]=((p+q)/2)[m]
    return w,o,at
def react(B,t,way,fps):
    """Does the body that was hit move with the blow right after? Speed picked up along the blow by head, chest or hips, m/s."""
    r=0;n=max(2,int(.2*fps));T=len(B.P)-1
    for k in('head','chest','hips'):
        x=soft(B.at(k),.07*fps);v=np.gradient(x,axis=0)*fps;r=max(r,float(((v[t:min(T,t+n+1)]@way).max())-(v[max(0,t-n):t+1]@way).mean()))
    return r
def across(A,B,limb,k):
    """The mirror rule. Two people face each other, so a strike with the right hand, foot or knee comes in on the target's left side, and the other way round.
    Returns how far (m) the strike is on the side it should be on (minus: past the middle, on the other side), that side's direction, and whether the target faces the striker."""
    f=np.array([1,0,1.]);lu,ru,lh,rh=[B.at(n)[k] for n in('leftUpperArm','rightUpperArm','leftUpperLeg','rightUpperLeg')];s=((lu+lh)-(ru+rh))*f;s/=np.linalg.norm(s)+1e-9
    to=(A.at('hips')[k]-B.at('hips')[k])*f;to/=np.linalg.norm(to)+1e-9;face=np.cross(s,[0,1,0])@to;s=s if limb.startswith('right') else -s
    return float((A.at(tip_of(limb)[0])[k]-(lu+ru+lh+rh)/4)@s),s,bool(face>.55)
def judge(BD,P,cam,fps):
    """Look at the 3D as the picture alone gives it, before anything is moved, and say how sure each hit is.
    Checked against fights with known answers: true touches measure under about 20 cm here, true misses mostly over 30 cm."""
    E=[];T=len(BD[0].P)-1;n=max(1,int(round(.13*fps)))
    for e in touches(P,cam,fps):
        A,B=BD[e['a']],BD[e['b']];G=gaps(A,e['limb'],B);w=np.arange(max(0,e['t']-n),min(T,e['t']+n+1));D=np.array([q[1] for q in G])[:,w];pic=[i for i,q in enumerate(G) if q[0] in PARTS.get(e['part'],(e['part'],))]
        low=D.min();mine=D[pic].min() if pic else 9
        if mine>low+.07:e['part']=G[int(np.unravel_index(D.argmin(),D.shape)[0])][0];e['part']='chest' if e['part']=='belly' else e['part']   # the 3D says another spot
        g=np.minimum.reduce([q[1] for q in G if q[0] in PARTS.get(e['part'],(e['part'],))]);k=int(w[g[w].argmin()]);p=A.at(tip_of(e['limb'])[0]);v=p[k]-p[max(0,k-n)];l=np.linalg.norm(v);way=v/l if l>1e-3 else np.array([0,0,1.])
        e['t3']=k;e['gap0']=float(g[k]);e['way']=[round(float(x),3) for x in way];e['speed3']=round(float(np.linalg.norm(p[k]-p[max(0,k-n)])/n*fps),2);e['react']=round(react(B,k,way,fps),2)
        seen=float(np.mean([P[e['a']]['state'][k][j]==0 for j in(LIMB[e['limb']][4] if e['limb'] in LIMB else KNEE[e['limb']][3])]));hid=seen<.6;c=e['gap0']-(.03 if e['react']>.9 else 0)
        x,_,front=across(A,B,e['limb'],k);e['front']=front;wide=.15 if 'hand' in e['limb'] else .25
        if front:
            nm=e['part'].split();want='left' if e['limb'].startswith('right') else 'right'
            if len(nm)==2 and nm[0]!=want:   # the arm or leg on the side the strike comes from, if it is about as near
                o=min(q[1][k] for q in G if q[0]==want+' '+nm[1])
                J={'thigh':25,'shin':27,'arm':13,'forearm':15}[nm[1]];S_=P[e['b']]['state'][k];lr=lambda s:S_[J+(s=='right')]==0
                if o<g[k]+(.2 if lr(want) and not lr(nm[0]) else .1):   # a limb that is seen beats one that is only guessed
                    pass
                else:want=None
                if want:e['part']=want+' '+nm[1];e['gap0']=float(max(o,0) if o>g[k] else o);c+=max(0,o-g[k])*.5
            if x<-wide:c+=.08   # far over on the wrong side: less sure
        c=max(c,e['d2'])   # nothing is nearer in 3D than it already looks in the picture
        e['sure']='confirmed' if c<.05 and not hid else 'probable' if c<.11 else 'uncertain' if c<.28 else 'miss';e['ok']=e['sure'] in('confirmed','probable');E.append(e)
    # a kick that lands is one hit, not also a hit by the hand it brushes past
    leg=lambda e:e['limb'].split()[0]
    return [e for e in E if not ('hand' in e['limb'] and e['part'].split()[-1] in('shin','thigh') and any(k is not e and 'hand' not in k['limb'] and k['a']==e['b'] and k['b']==e['a'] and k['sure']!='miss' and leg(k)==e['part'].split()[0] and abs(k['t3']-e['t3'])<=.3*fps for k in E))]
def limits(b,state,fps):
    """Joints only go where joints can go: knees bend to the front, a foot stays in line with its shin and knee."""
    from outline import knees,unit
    T=len(b.P)-1;L,R=b.at('leftUpperLeg'),b.at('rightUpperLeg');C=b.at('chest')
    for s,j in(('left',27),('right',28)):
        hid=soft((np.asarray(state)[:T,j]>0).astype(float),.12*fps);ia,ib,ic=[b.ix[s+x] for x in('UpperLeg','LowerLeg','Foot')];H,K,A=[b.at(s+x) for x in('UpperLeg','LowerLeg','Foot')];N,f=knees(H,K,A,L,R,C,hid);mv=np.linalg.norm(N-K,axis=1)
        for t in np.where(mv>.004)[0]:
            Ga=b.b(K[t]-H[t],N[t]-H[t])@b.G[t+1,ia];Gb=b.b(A[t]-K[t],A[t]-N[t])@b.G[t+1,ib];Gc=b.G[t+1,ic]
            for i,Q in((ia,b.G[t+1,b.J[ia][1]].T@Ga),(ib,Ga.T@Gb),(ic,Gb.T@Gc)):q=b.col[i]+sum('pos' in z for z in b.J[i][3]);b.M[t+1,q:q+3]=b.e(Q)
        toe=next((x for x in(s+'ToeBase',s+'Toes') if x in b.ix),None)
        if toe is None:continue
        b.fk();K,A,X=b.at(s+'LowerLeg'),b.at(s+'Foot'),b.at(toe);sh=unit(A-K);tv=X-A;ln=np.linalg.norm(tv,axis=1,keepdims=True);tv=tv/(ln+1e-9)
        d=K-H-unit(A-H)*((K-H)*unit(A-H)).sum(1,keepdims=True);w=np.clip((np.linalg.norm(d,axis=1)-.03)/.07,0,1)[:,None];k=unit(unit(d)*w+f*(1-w));k=unit(k-sh*(k*sh).sum(1,keepdims=True));lat=np.cross(sh,k)
        x,y,z=[(tv*q).sum(1) for q in(k,sh,lat)];x2=np.maximum(x,.42);z2=np.clip(z,-.5,.5);y2=np.clip(y,-.6,.95);far=np.abs(x2-x)+np.abs(z2-z)+np.abs(y2-y);new=unit(k*x2[:,None]+sh*y2[:,None]+lat*z2[:,None])
        low=(.012-A[:,1])/(ln[:,0]+1e-9);dig=(new[:,1]<low)&(low<.9);h_=np.sqrt(np.maximum(1-low**2,0));fl=unit((new*.5+k+.5*unit(np.cross(L-R,C-(L+R)/2)))*[1,0,1]);new=np.where(dig[:,None],fl*h_[:,None]+np.array([0,1,0])*low[:,None],new);far=np.where(dig,1,far)   # toes stay above the floor
        for t in np.where(far>.01)[0]:
            G=b.b(tv[t],new[t])@b.G[t+1,ic];q=b.col[ic]+sum('pos' in c for c in b.J[ic][3]);b.M[t+1,q:q+3]=b.e(b.G[t+1,ib].T@G)
        b.fk()
ANKLE=.095
G9=9.81
WT=[('hips',.24),('chest',.30),('head',.08),('leftLowerArm',.05),('rightLowerArm',.05),('leftUpperLeg',.05),('rightUpperLeg',.05),('leftLowerLeg',.06),('rightLowerLeg',.06),('leftFoot',.03),('rightFoot',.03)]
def balance(b):return sum(w*b.at(n) for n,w in WT if n in b.ix)/sum(w for n,w in WT if n in b.ix)
def leap(b,p,fps):
    """How high somebody jumps. The tracker gives a pose without a height, so a jump came out as legs tucked up under hips that stay where they are. While neither foot stands, the film says how far the hips went up; what it says has to fit a throw and a fall."""
    T=len(b.P)-1;pl=getattr(b,'plant',None);o=[]
    if pl is None or p.get('world') is None:return o
    Y=np.asarray(p['world'])[:T,[23,24],1].mean(1);st=np.asarray(p['state'])[:T];sg=1;hip=b.at('hips')[:,1].copy();no=~(np.asarray(pl[0])[:T].astype(bool)|np.asarray(pl[1])[:T].astype(bool));v=b.at('chest')-b.at('hips');up=v[:,1]/(np.linalg.norm(v,axis=1)+1e-9);L=np.minimum(b.at('leftFoot')[:,1],b.at('rightFoot')[:,1])
    if np.corrcoef(Y,-np.asarray(p['px'])[:T,[23,24],1].mean(1))[0,1]<0:Y=-Y;sg=-1
    A=sg*np.asarray(p['world'])[:T,[27,28],1].min(1) if sg>0 else (-np.asarray(p['world'])[:T,[27,28],1]).min(1);cand=[]
    for x,y in runs(no):   # from when the lower foot really leaves the floor in the film until it is back
        if x<2:continue
        n=max(2,int(.07*fps));s=np.arange(x,y);z=np.median(A[y:y+n]) if y<=T-3 else np.median(A[T-n:T]);off=A[x:y]-np.interp(s,[x-1,y],[np.median(A[max(0,x-n):x]),z])>.06;r=runs(off)
        if r:u,w=max(r,key=lambda q:q[1]-q[0]);cand.append((max(2,x+u-1),min(T-3,x+w+1)))
    for x,y in cand:
        D=(y-x)/fps
        if x<2 or y>T-3 or not .2<=D<=1.6 or up[x:y].min()<.5 or (st[x:y][:,[23,24]]>0).mean()>.3:continue
        n=max(2,int(.07*fps));s=(np.arange(x,y)-x+1)/(y-x+1);e=lambda q:q[x:y]-(np.median(q[max(0,x-n):x+1])*(1-s)+np.median(q[y-1:y+n])*s);q=4*s*(1-s);film=e(Y);own=e(hip);h=float((film*q).sum()/(q@q));f=film-h*q;fit=1-(f@f)/(film@film+1e-9)
        if h<.2 or fit<.7:continue
        top=G9*D**2/8;hang=h<.55*top;h=min(h,G9*(D*1.1)**2/8);d=np.zeros((T,3));d[x:y,1]=np.maximum((soft(film,.1*fps) if hang else h*q)-own,0)   # films let people float: longer in the air than that height allows. Then the film decides, not the parabola
        d[:,1]=soft(d[:,1],max(1,.05*fps));b.shift(d);o.append((int(x),int(y)-1,round(h,2),round(float(fit),2),bool(hang)))
    b.leaps=o;return o
def physics(b,state,fps):
    """Weight is real. Nobody hangs in the air: with both feet up the body is thrown and falls back, or it was never up. Nobody drops faster than gravity pulls."""
    T=len(b.P)-1;st=np.asarray(state)[:T];L,R=b.at('leftFoot')[:,1],b.at('rightFoot')[:,1];low=np.minimum(L,R);hip=b.at('hips')[:,1];v=b.at('chest')-b.at('hips');up=v[:,1]/(np.linalg.norm(v,axis=1)+1e-9)>.75;tall=np.median(hip);flat=v[:,1]/(np.linalg.norm(v,axis=1)+1e-9)<.5;fly=np.zeros(T,bool);dn=np.zeros(T);out=[]
    seen=np.where(L<R,st[:,27]==0,st[:,28]==0)
    for x,y in runs(low>ANKLE+.035):
        c=low[x:y].max()-ANKLE;far=2*np.sqrt(2*(c+.12)/G9)+.1;real=(y-x)/fps<far and (y-x)>=.1*fps and seen[x:y].mean()>.5 and up[x:y].all() and hip[x:y].max()>tall and c>.06
        if flat[x:min(T,y+int(.35*fps))].any():real=False   # going down backwards: the heels stay on the floor
        falls=flat[x:min(T,y+int(.35*fps))].any()
        if real:fly[x:y]=True;out.append((int(x),int(y)-1,round(float(c),2)))
        elif falls or up[x:y].mean()>.5 or hip[x:y].max()<tall:dn[x:y]=low[x:y]-ANKLE
    for x,y,_,_,hang in getattr(b,'leaps',None) or []:   # the film showed this one
        dn[x:y+1]=0;a_=[t for t in range(x,y+1) if low[t]>ANKLE+.02];
        if hang:fly[x:y+1]=False
        elif a_:fly[a_[0]:a_[-1]+1]=True
    if dn.max()>0:   # it was only a bad guess of the height: put the lower foot back on the floor
        d=np.zeros((T,3));d[:,1]=-np.minimum(soft(dn,.12*fps)*1.02,np.maximum(low-ANKLE+.01,0));b.shift(d)
    C=balance(b);y=C[:,1];k=G9/fps**2;D2=np.diff(np.eye(T),2,axis=0);air=np.array([fly[t:t+3].all() for t in range(T-2)]) if T>2 else np.zeros(0,bool)
    if T>4:
        z=y.copy()
        for _ in range(25):   # in the air exactly gravity; on the ground never more than gravity
            a=D2@z;w=np.where(air,40.,np.where(a<-k*1.02,12.,0.));N=np.eye(T)+(D2*w[:,None]).T@D2*1.;q=np.linalg.solve(N,y-(D2*w[:,None]).T@np.full(T-2,k));
            if np.abs(q-z).max()<1e-4:z=q;break
            z=q
        d=np.zeros((T,3));d[:,1]=np.clip(z-y,-.2,.2)
        if air.any():   # and no change of course either
            w=np.where(air,40.,0.);N=np.eye(T)+(D2*w[:,None]).T@D2
            for i in(0,2):d[:,i]=np.clip(np.linalg.solve(N,C[:,i])-C[:,i],-.12,.12)
        b.shift(d)
    b.jumps=out
def ground(b,fps):
    """Feet belong on the floor: nobody sinks into it, and a foot that stands still stands on it."""
    T=len(b.P)-1;v=b.at('chest')-b.at('hips');lie=soft(np.clip((np.degrees(np.arccos(np.clip(v[:,1]/(np.linalg.norm(v,axis=1)+1e-9),-1,1)))-58)/14,0,1),.15*fps)
    if lie.max()>.3:   # flat means flat: hips and chest at one height, no bridge
        w=lie*np.clip((.35-v[:,1]/(np.linalg.norm(v,axis=1)+1e-9))/.1,0,1);w=soft(w,.1*fps);root=next(i for i,j in enumerate(b.J) if j[1]<0);q=b.col[root]+3
        for t in np.where(w>.02)[0]:
            g=v[t].copy();g[1]=g[1]*(1-w[t])+.02*w[t];b.M[t+1,q:q+3]=b.e(b.b(v[t],g)@b.G[t+1,root])
        b.fk()
    if lie.max()>.3:   # a body on the ground rests on its back and hips, and its feet lie on the floor
        low=np.minimum.reduce([b.at('hips')[:,1]-.11,b.at('chest')[:,1]-.13,b.at('head')[:,1]-.1]);d=np.zeros((T,3));d[:,1]=-soft(low,.12*fps)*lie;b.shift(d)
        for x,y_ in runs(lie>.85):   # lying still: the body stays where it came down
            h=b.at('hips')[:,[0,2]];i0=min(y_-1,x+int(.15*fps));spot=np.median(h[i0:min(y_,i0+max(3,int(.2*fps)))],0);e=np.zeros((T,3));k=np.zeros(T);k[x:y_]=1;k[i0:y_]=1
            if y_>=T-1:k[y_:]=1
            k=soft(k,.25*fps);e[:,[0,2]]=(spot-h)*k[:,None];b.shift(e)
        for s in('left foot','right foot'):
            y=b.at(LIMB[s][2])[:,1].copy();m=np.clip(np.clip(y,.06,.1)-y,-.6,.6)*lie
            kn_=b.at(LIMB[s][1])[:,1];need=soft(np.clip((.16-kn_)/.1,0,1),.1*fps)*lie*.8
            for t in np.where((np.abs(m)>.004)|(need>.02))[0]:b.reach(s,t,np.array([0,m[t],0.]),float(need[t]))
    f=[b.at('leftFoot')[:,1],b.at('rightFoot')[:,1]];low=np.minimum(*f);r=max(2,int(.12*fps))
    up=np.maximum(ANKLE-.01-low,0)*(1-lie);g=np.pad(up,r,mode='edge');up=np.maximum(soft(np.array([g[t:t+2*r+1].max() for t in range(T)]),.1*fps),up);d=np.zeros((T,3));d[:,1]=up;b.shift(d);ez=max(2,int(.12*fps))
    for s,pl in zip(('left foot','right foot'),getattr(b,'plant',None) or ()):
        y=b.at(LIMB[s][2])[:,1].copy();w=soft(np.asarray(pl)[:T].astype(float),ez/2);m=np.clip((ANKLE-y)*w,-.07,.07)
        for t in np.where(np.abs(m)>.004)[0]:b.reach(s,t,np.array([0,m[t],0.]))
def steps(b,fps):
    """Footprints: every time a foot stands still, where, which way it points, and from when to when."""
    o=[]
    for s,pl in zip(('left','right'),getattr(b,'plant',None) or ()):
        X=b.at(s+'Foot');toe=b.at(s+'ToeBase') if s+'ToeBase' in b.ix else b.at(s+'Toes') if s+'Toes' in b.ix else None
        for x,y in runs(np.asarray(pl)[:len(X)]):
            if y-x<max(3,.1*fps):continue
            v=np.median(toe[x:y]-X[x:y],0) if toe is not None else np.array([0,0,1.]);o.append(dict(foot=s,t0=int(x),t1=int(y)-1,at=[round(float(q),3) for q in np.median(X[x:y],0)],to=round(float(np.degrees(np.arctan2(v[0],v[2]))),0)))
    return sorted(o,key=lambda q:q['t0'])
def meet(BD,P,cam,fps):
    """Bring real hits together and stop bodies from going through each other. The picture decides what is a hit; nothing is pulled together to make one."""
    E=judge(BD,P,cam,fps) if len(BD)>1 else [];T=len(BD[0].P)-1;go=cam.get('go');z=np.tile([0,0,1.],(T,1)) if go is None else np.stack([-np.sin(go['yaw']),0*go['yaw'],np.cos(go['yaw'])],1)
    for e in E:
        # how much nearer in depth would make them touch
        A,B,k=BD[e['a']],BD[e['b']],e['t3'];p=A.at(tip_of(e['limb'])[0])[k];best=0;cur=e['gap0']
        if e['ok']:
            S=[(B.at(a)[k:k+1],B.at(b)[k:k+1],w) for a,b,w,nm in SEG if nm in PARTS.get(e['part'],(e['part'],))]
            x,sd,_=across(A,B,e['limb'],k);sd=sd@z[k] if e['front'] and x>-.3 else 0;low=9
            for d in np.linspace(-.16,.16,33):
                r=min(np.linalg.norm(near((p+z[k]*d)[None],a,b)[0]-p-z[k]*d)-w-tip_of(e['limb'])[1] for a,b,w in S);q=max(r,0)+.8*max(0,.05-x-sd*d)*(abs(sd)>.4)+.12*abs(d)
                if q<low:low,best=q,d
        e['dz']=float(best)
    # a small, short correction of the distance between two people around each real hit, shared by both
    for i in range(len(BD)):
        for j in range(i+1,len(BD)):
            q=[(e['t3'],e['dz'] if e['a']==i else -e['dz'],1. if e['sure']=='confirmed' else .6) for e in E if e['ok'] and {e['a'],e['b']}=={i,j}]
            if not q:continue
            t=np.arange(T);w=np.array([x[2]*np.exp(-.5*((t-x[0])/(.45*fps))**2) for x in q]);d=(np.array([x[1] for x in q])[:,None]*w).sum(0)/(w.sum(0)+.35);d=soft(np.clip(d,-.16,.16),.6*fps);BD[i].shift(.5*d[:,None]*z);BD[j].shift(-.5*d[:,None]*z)
    # bodies are solid: ease them apart along the floor where trunks or limbs overlap
    for _ in range(6):
        for i in range(len(BD)):
            for j in range(i+1,len(BD)):
                w,o,_=inside(BD[i],BD[j]);w=np.maximum(w-.02,0)
                if w.max()<=0:continue
                o=o*[1,0,1];l=np.linalg.norm(o,axis=1);sep=(BD[i].at('hips')-BD[j].at('hips'))*[1,0,1];o=np.where(l[:,None]>.3,o,sep);s=(o*sep).sum(1)<0;o[s]=sep[s];o=o/(np.linalg.norm(o,axis=1,keepdims=True)+1e-9)
                r=max(2,int(.2*fps));f=np.pad(w,r,mode='edge');f=np.array([f[t:t+2*r+1].max() for t in range(T)]);d=soft(o,.5*fps)*soft(np.minimum(f,.22),.45*fps)[:,None]*.8;BD[i].shift(.5*d);BD[j].shift(-.5*d)
    for b,p_ in zip(BD,P):leap(b,p_,fps);physics(b,p_['state'],fps);ground(b,fps)
    # feet that stood still before everyone was moved into place stand still again
    ez=max(2,int(.17*fps))
    for b in BD:
        for s,pl in zip(('left foot','right foot'),getattr(b,'plant',None) or ()):
            X=b.at(LIMB[s][2]).copy();mv=np.zeros((T,3));den=np.zeros(T);pl=np.asarray(pl)[:T]
            for x,y in runs(pl):
                spot=np.median(X[x:y],0)
                for t in range(max(0,x-ez),min(T,y+ez)):
                    if pl[t] and not x<=t<y:continue
                    k_=0 if x<=t<y else (x-t if t<x else t-y+1);q=.5+.5*np.cos(np.pi*k_/(ez+1));u=min(max(t,x),y-1);mv[t]+=q*(spot-X[u])*[1,0,1];den[t]+=q
            mv/=np.maximum(den,1)[:,None];l=np.linalg.norm(mv,axis=1,keepdims=True);mv*=np.minimum(1,.14/np.maximum(l,1e-6))
            for t in np.where(l[:,0]>.002)[0]:b.reach(s,t,mv[t])
    for b,p_ in zip(BD,P):limits(b,p_['state'],fps)
    # the last centimetres: the arm or leg itself
    r=max(2,int(.13*fps))
    for e in E:
        if not e['ok']:continue
        A,B=BD[e['a']],BD[e['b']];g,n=gap_to(A,e['limb'],B,e['part']);k=e['t3'];m=np.clip(g[k]+.012,-.16,.13);mv=n[k]*m
        for t in range(max(0,k-r),min(T,k+r+1)) if e['limb'] in LIMB else ():A.reach(e['limb'],t,mv*(.5+.5*np.cos(np.pi*(t-k)/(r+1))))
        g,_=gap_to(A,e['limb'],B,e['part']);e['gap']=float(g[k]);e['at']=[round(float(x),3) for x in A.at(tip_of(e['limb'])[0])[k]]
    for e in E:
        if 'at' not in e:e['at']=[round(float(x),3) for x in BD[e['a']].at(tip_of(e['limb'])[0])[e['t3']]];e['gap']=e['gap0']
    return [e for e in E if e['sure']!='miss']
