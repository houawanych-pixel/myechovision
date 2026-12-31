"""Someone lying on the floor. The joint tracker was never taught people who lie down, its guesses there are worthless; the outline is still good.
So the hips and both legs are laid on the floor, in the shared room, seen through the film's own camera, until they fill the outline. Anatomy decides the rest:
the knee is the high point and the calf comes down from it, the kneecap looks up or outward, and at rest the feet roll outward, never inward."""
import numpy as np
from outline import unpack,unit,runs
from rigid import soft
NEED=.03
NP=13   # hips x, z, heading | per leg: lift, spread, where the calf heads, ankle height, roll outward
LO=np.radians([0,0,0,-4,-12,-100,0,0]);HI=np.radians([0,0,0,75,65,75,0,75])
def cameras(cam,T):
    """One 3x4 matrix per frame, whatever the camera does."""
    from space import project
    r=np.random.default_rng(1);X=r.uniform([-1.6,0,-1.6],[1.6,1.6,1.2],(40,3));Y=project(cam,np.tile(X,(T,1,1)));H=np.c_[X,np.ones(40)];o=[]
    for t in range(T):
        A=np.concatenate([np.c_[H,np.zeros((40,4)),-H*Y[t,:,:1]],np.c_[np.zeros((40,4)),H,-H*Y[t,:,1:]]]);s=np.array([1.]*8+[500.]*4);v=np.linalg.svd(A/s*1.)[2][-1]/s;P=v.reshape(3,4);o.append(P*np.sign((H@P[2]).mean()))
    return o
def pose(q,g):
    """Parameters (N,13) to hips, knees, ankles, toes and the way the kneecaps look. g: fixed sizes."""
    N=len(q);hip=np.stack([q[:,0],np.full(N,g['hy']),q[:,1]],1);h=np.stack([np.cos(q[:,2]),0*q[:,2],np.sin(q[:,2])],1);left=np.cross(h,g['up_']);o=dict(hips=hip,chest=hip+h*g['trunk']+[0,.02,0],head=hip+h*(g['trunk']+.38),h=h,left=left);bad=np.zeros(N)
    for i,(s,sg) in enumerate((('left',1),('right',-1))):
        e,a,z,c,ro=q[:,3+5*i:8+5*i].T;out=left*sg;d=lambda a:-h*np.cos(a)[:,None]+out*np.sin(a)[:,None];H=hip+out*g['wide']/2;U=g['up_']
        u1=d(a)*np.cos(e)[:,None]+U*np.sin(e)[:,None];K=H+u1*g['l1'];y=np.clip((g['ay']+c-K[:,1])/g['l2'],-1,1);u2=d(z)*np.sqrt(1-y*y)[:,None]+U*y[:,None];A=K+u2*g['l2'];co=(u1*u2).sum(1);si=np.sqrt(np.clip(1-co*co,0,1))
        rest=U*np.cos(ro)[:,None]+out*np.sin(ro)[:,None];k1=u1*co[:,None]-u2;w=np.clip(si/.5,0,1)[:,None];k=unit(unit(k1)*w+rest*(1-w)+1e-6);kc=unit(k-u1*(k*u1).sum(1,keepdims=True));k2=unit(k-u2*(k*u2).sum(1,keepdims=True))
        bad+=si**2*np.maximum(0,.15-(k1/(si[:,None]+1e-6)*(U+out)).sum(1))**2*6+np.maximum(0,-co-.75)*4   # kneecap up or outward, no knee folded double
        f=k2*np.cos(ro*.8)[:,None]+np.cross(u2,k2)*(np.sin(ro*.8)*np.sign((np.cross(u2,k2)*out).sum(1)+1e-9))[:,None];f=unit(f+u2*.45);T_=A+f*g['foot'];dy=np.maximum(.025-T_[:,1],0);f=unit(f*g['foot']+U*dy[:,None]);T_=A+f*g['foot']
        o.update({s+'H':H,s+'K':K,s+'A':A,s+'T':T_,s+'c':kc,s+'k':k2,s+'f':f,s+'1':u1,s+'2':u2})
    return o,bad
CAP=[('hips','chest',.15),('chest','head',.09),*((s+a,s+b,r) for s in('left','right') for a,b,r in(('H','K',.078),('K','A',.05),('A','T',.04)))]
def cost(q,g,fr):
    o,bad=pose(q,g);return fits(o,fr)+bad+sum(w*(1-o[k]@d) for k,d,w in fr['like'])+.05*(((q-fr['rest'])/fr['tol'])**2).sum(1),o
def fits(o,fr):
    """How badly hips and legs explain the outline: 0 is perfect."""
    P=fr['P'];pr=lambda X:(lambda Y:(Y[:,:2]/Y[:,2:],P[2,:3]@np.zeros(3)+Y[:,2]))(X@P[:,:3].T+P[:,3]);C={k:pr(o[k]) for k in{x for c in CAP for x in c[:2]}};px=fr['px'];best=np.full((len(o['hips']),len(px)),9.);out=0
    for a,b,r in CAP:
        (A,za),(B,zb)=C[a],C[b];d=B-A;L=(d*d).sum(1)+1e-6;v=px[None]-A[:,None];k=np.clip((v*d[:,None]).sum(2)/L[:,None],0,1);z=za[:,None]*(1-k)+zb[:,None]*k;D=np.linalg.norm(v-d[:,None]*k[...,None],axis=2)*z/fr['f']-r;best=np.minimum(best,D)
        if a in('hips','chest'):continue
        n=unit(np.stack([-d[:,1],d[:,0]],1))
        for k_ in(.1,.4,.7,1.):
            zz=za*(1-k_)+zb*k_
            for sd in(-.8,0,.8):
                S=A+d*k_+n*(sd*r*fr['f']/zz)[:,None];i=np.clip((S/fr['g']).astype(int),0,[fr['D'].shape[1]-1,fr['D'].shape[0]-1]);off=(S[:,0]<0)|(S[:,0]>=fr['W'])|(S[:,1]<0)|(S[:,1]>=fr['H']);out=out+np.where(off,0,np.minimum(fr['D'][i[:,1],i[:,0]]*zz/fr['f'],.3))**2/24
    e=np.clip(best,0,.2)**2
    return 60*e.mean(1)+60*out
def search(g,fr,m,sd,n,it,rng):
    b=(9e9,m)
    for k in range(it):
        q=m+rng.standard_normal((n,NP))*sd;q[0]=b[1]
        for i in(0,1):j=3+5*i;q[:,j:j+5]=np.clip(q[:,j:j+5],[*LO[3:6],0,0],[*HI[3:6],.25,HI[7]])
        c,_=cost(q,g,fr);i=np.argsort(c)[:n//8];m=.2*m+.8*q[i].mean(0);sd=np.maximum(.25*sd+.75*q[i].std(0)*1.1,1e-3)
        if c[i[0]]<b[0]:b=(c[i[0]],q[i[0]].copy())
    return b
TELL=1.
def lay(b,masks,others,cam,W,H,fps,conf=None):
    T=len(b.P)-1;at=b.at;v=at('chest')-at('hips');lie=np.degrees(np.arccos(np.clip(v[:,1]/(np.linalg.norm(v,axis=1)+1e-9),-1,1)))>72;ns=['UpperLeg','LowerLeg','Foot'];b.down=[]
    for x,y in runs(lie):
        if y-x<.25*fps:continue
        L,R=at('leftUpperLeg'),at('rightUpperLeg');f=np.cross(L-R,v);back=np.median(f[x:y,1])>0
        if not back:continue   # face down: another anatomy, left as it is
        toe=[s for s in('leftToes','leftToeBase') if s in b.ix][0][4:];N=np.linalg.norm;md=lambda a,c:float(np.median(N(at(a)-at(c),axis=1)))
        g=dict(hy=.12,trunk=md('chest','hips')+.1,wide=N(L-R,axis=1).mean(),l1=md('leftUpperLeg','leftLowerLeg'),l2=md('leftLowerLeg','leftFoot'),foot=md('leftFoot','left'+toe)+.05,ay=.07,up_=np.array([0,1.,0]))
        P=cameras(cam,T);keys=[];rng=np.random.default_rng(0);st=max(1,round(fps/10))
        for t in sorted({*range(x,y,st),y-1}):
            if t>=len(masks) or masks[t] is None:continue
            M=masks[t];gr=W/M.shape[1];O=np.zeros_like(M)
            for o in others:
                if t<len(o) and o[t] is not None:q=o[t];O|=q|np.roll(q,1,0)|np.roll(q,-1,0)|np.roll(q,1,1)|np.roll(q,-1,1)
            m=M&~O
            if m.sum()<60:continue
            yy,xx=np.where(m);pt=np.c_[xx,yy];e=m&~(np.roll(m,1,0)&np.roll(m,-1,0)&np.roll(m,1,1)&np.roll(m,-1,1));ey,ex=np.where(e);Y,X=np.mgrid[:M.shape[0],:M.shape[1]];D=np.sqrt(((Y.ravel()[:,None]-ey)**2+(X.ravel()[:,None]-ex)**2).min(1)).reshape(M.shape)*gr;D[m|O]=0
            h=at('chest')[t]-at('hips')[t];p=P[t];f_=N(np.cross(p[0,:3],p[2,:3]))/N(p[2,:3])**2;p=p/N(p[2,:3]);rest=np.r_[at('hips')[t,[0,2]],np.arctan2(h[2],h[0]),np.radians([20,14,8]),0,np.radians(55),np.radians([20,14,8]),0,np.radians(55)]
            like=[]
            for s_,j in(('left',0),('right',1)):
                for k,a_,c_,i_ in(('1','UpperLeg','LowerLeg',25),('2','LowerLeg','Foot',27)):d_=at(s_+c_)[t]-at(s_+a_)[t];sure=0 if conf is None else float(np.median(conf[max(0,t-2):t+3,i_+j]));like.append((s_+k,d_/N(d_),TELL*np.clip((sure-.5)/.4,0,1)))
            keys.append((t,dict(like=like,P=p,f=f_,g=gr,D=D,W=W,H=H,px=(pt[rng.permutation(len(pt))[:220]]+.5)*gr,rest=rest,tol=np.r_[.35,.35,.5,.5,.4,.7,.06,.5,.5,.4,.7,.06,.5])))
        if len(keys)<3:continue
        sd=np.r_[.3,.3,.35,.35,.35,.5,.05,.4,.35,.35,.5,.05,.4];C=[]
        for t,fr in keys:   # several honest tries for every moment
            c=[]
            for e1,a1,z1,e2,a2,z2 in((20,14,8,20,14,8),(50,10,0,10,40,40),(10,40,40,50,10,0),(50,20,10,50,20,10),(45,40,-40,10,20,20)):m=fr['rest'].copy();m[[3,4,5,8,9,10]]=np.radians([e1,a1,z1,e2,a2,z2]);c.append(search(g,fr,m,sd,200,7,rng))
            C.append(c)
        S=np.array([[c[0] for c in k] for k in C]);Q=np.array([[c[1] for c in k] for k in C]);sc=np.r_[.1,.1,.2,.25,.25,.35,.08,.6,.25,.25,.35,.08,.6];E=S[0].copy();B=[]
        for i in range(1,len(C)):tr=E[:,None]+.02*(((Q[i-1][:,None]-Q[i][None])/sc)**2).sum(2);B.append(tr.argmin(0));E=tr.min(0)+S[i]
        k=[int(E.argmin())]
        for p in B[::-1]:k.append(int(p[k[-1]]))
        q=np.array([Q[i][j] for i,j in enumerate(k[::-1])])
        for ps in range(3):   # neighbours pull each other together
            for i in range(len(q)):nb=np.mean([q[j] for j in(i-1,i+1) if 0<=j<len(q)],0);fr=dict(keys[i][1]);fr['rest']=nb;fr['tol']=sc*2;q[i]=search(g,fr,q[i]*.7+nb*.3,sc*.6,200,6,rng)[1]
        # was the tracker right after all? Then it knows better than a flat outline
        def now(t):h=at('chest')[t]-at('hips')[t];h=h/N(h);o={'hips':at('hips')[t],'chest':at('hips')[t]+h*g['trunk'],'head':at('hips')[t]+h*(g['trunk']+.38)};o.update({s+a:at(s+n)[t] for s in('left','right') for a,n in(('H','UpperLeg'),('K','LowerLeg'),('A','Foot'),('T',toe))});return {k:v[None] for k,v in o.items()}
        was=np.array([fits(now(t),fr)[0] for t,fr in keys]);new=np.array([fits(pose(q[i:i+1],g)[0],keys[i][1])[0] for i in range(len(q))]);gain=float(np.median(was-new));b.down.append((int(x),int(y)-1,round(float(np.median(was)),3),round(float(np.median(new)),3)))
        if gain<NEED:continue
        tk=np.array([k[0] for k in keys]);qa=np.stack([soft(np.interp(np.arange(x,y),tk,q[:,j]),.1*fps) for j in range(NP)],1);o,_=pose(qa,g);w=np.zeros(T);w[x:y]=1;w=soft(w,.12*fps);w[x:y]=np.clip((np.arange(y-x)+1)/(.2*fps),0,1) if x>0 else 1
        if y>=T-1:w[y:]=1
        put(b,o,qa,x,y,w,toe)
def put(b,o,qa,x,y,w,toe):
    root=next(i for i,j in enumerate(b.J) if j[1]<0);fr=lambda k,d:np.stack([np.cross(-d,k),-d,k],1)
    def mix(A,B,k):
        R=A.T@B;c=np.clip((np.trace(R)-1)/2,-1,1);an=np.arccos(c)*k
        if np.arccos(c)<1e-4:return A
        ax=np.array([R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1]]);ax/=np.linalg.norm(ax)+1e-9;K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]);return A@(np.eye(3)+np.sin(an)*K+(1-np.cos(an))*K@K)
    def give(t,i,G):
        p=b.J[i][1];q=b.col[i]+sum('pos' in c for c in b.J[i][3]);b.M[t+1,q:q+3]=b.e(G if p<0 else b.G[t+1,p].T@G);b.fk([t+1]);b.G[t+1,i]=G
    for t in range(x,y):
        i=t-x;k=w[t];h=b.at('chest')[t]-b.at('hips')[t];a=np.arctan2(h[2],h[0]);d=(qa[i,2]-a+np.pi)%(2*np.pi)-np.pi;c,s=np.cos(-d*k),np.sin(-d*k);Y=np.array([[c,0,s],[0,1,0],[-s,0,c]]);give(t,root,Y@b.G[t+1,root])
        m=(b.at('leftUpperLeg')[t]+b.at('rightUpperLeg')[t])/2;mv=(o['hips'][i]-m)*[1,0,1]*k;b.M[t+1,:3]+=mv/b.u;b.fk([t+1])
        for s in('left','right'):
            for n,ks,ds in(('UpperLeg','c','1'),('LowerLeg','k','2')):j=b.ix[s+n];give(t,j,mix(b.G[t+1,j],fr(o[s+ks][i],o[s+ds][i]),k))
            j=b.ix[s+'Foot'];f=o[s+'f'][i];u=o[s+'2'][i];v0=b.J[b.ix[s+toe]][2];v0=v0/np.linalg.norm(v0);n=unit(-u+f*(u@f));tl=np.arctan2(-v0[1],v0[2]);z=f*np.cos(tl)+n*np.sin(tl);yy=n*np.cos(tl)-f*np.sin(tl);give(t,j,mix(b.G[t+1,j],np.stack([np.cross(yy,z),yy,z],1),k))
    b.fk()
