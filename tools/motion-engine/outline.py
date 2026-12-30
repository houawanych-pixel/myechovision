"""Legs the tracker cannot see, followed by the outline of the body. The thigh runs from the hip through the part of the outline that nothing else explains,
out over the edge of the picture if that is where it goes; the knee hangs from the thigh, the calf from the knee, the foot reaches for the floor.
The whole clip is solved at once, so a leg that is out of sight stays where it was going instead of swinging round."""
import numpy as np,base64
from rigid import runs,soft
LEGS=((23,25,27,(29,31)),(24,26,28,(30,32)));TH=np.radians(np.arange(-115,116,5.));RS=np.array([1.,.88,.74,.58,.4])
A_,R_=[x.ravel() for x in np.meshgrid(TH,RS,indexing='ij')]
BAL=.35
def unpack(s,W,H):
    """Outlines as they arrive: one packed picture per frame, long side 160."""
    g=max(W,H)/160;w,h=int(W/g+.5),int(H/g+.5);o=[]
    for q in s:
        if q is None:o.append(None);continue
        b=np.frombuffer(base64.b64decode(q),np.uint8) if isinstance(q,str) else np.asarray(q);o.append(np.unpackbits(b)[:w*h].reshape(h,w).astype(bool))
    return o,g
def seg(P,a,b):
    d=b-a;k=np.clip(((P-a)@d)/(d@d+1e-9),0,1);return np.linalg.norm(P-a-k[...,None]*d,axis=-1)
def best_path(U,step,rstep):
    """Cheapest way through the clip. Turning costs, more the faster it goes."""
    T,n=U.shape;na,nr=len(TH),len(RS);Ta=((TH[:,None]-TH[None])/step)**2;Tr=((RS[:,None]-RS[None])/rstep)**2;C=U[0].reshape(na,nr);B=[]
    for t in range(1,T):
        x=C[None]+Ta[:,:,None];i=x.argmin(1);x=x.min(1);y=x[:,None,:]+Tr[None];j=y.argmin(2);y=y.min(2);B.append((i,j));C=y+U[t].reshape(na,nr)
    a,r=np.unravel_index(C.argmin(),C.shape);o=[(a,r)]
    for i,j in B[::-1]:r2=j[a,r];a2=i[a,r2];a,r=a2,r2;o.append((a,r))
    o=np.array(o[::-1]);return TH[o[:,0]],RS[o[:,1]]
def unit(v):return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
def knees(H,K,A,L,R,C,hid):
    """A knee points to the front of the body, give or take what the hip can turn. Hip and ankle stay, only the knee moves round the line between them.
    H, K, A: this leg. L, R: both hips. C: chest. hid: 0 to 1, how much the leg is a guess; a guess gets less room."""
    side=unit(L-R);up=unit(C-(L+R)/2);fw=unit(np.cross(side,up));e=unit(A-H);dn=-up;c=(dn*e).sum(1,keepdims=True);v=np.cross(dn,e);f=fw+np.cross(v,fw)+np.cross(v,np.cross(v,fw))/np.maximum(1+c,.05);f=unit(f-e*(f*e).sum(1,keepdims=True))
    m=H+e*((K-H)*e).sum(1,keepdims=True);d=K-m;n=np.linalg.norm(d,axis=1,keepdims=True);q=d/(n+1e-9);x=(q*f).sum(1,keepdims=True);l=q-f*x;lo=(.45+.75*hid)[:,None];return m+unit(f*np.maximum(x,lo)+l)*n,f
def fallen(px,nw,st,size,W,H,fps,M,O,g):
    """Someone whose whole outline is flat is lying down, whatever the joints say. The trunk goes down the way it was falling and stays down until the outline rises again."""
    T=len(px);h=np.full(T,np.nan);hip=np.percentile(px[:,[23,24],1],15)
    for t in range(T):
        if M[t] is None:continue
        m=M[t].copy()
        for o in O:
            if o[t] is not None:
                q=o[t];m&=~(q|np.roll(q,1,0)|np.roll(q,-1,0)|np.roll(q,1,1)|np.roll(q,-1,1))
        y,x=np.where(m)
        if len(y)<40 or len(y)<.55*M[t].sum():continue   # mostly behind someone: the rest says nothing about height
        a,b=np.percentile(y,[2,98])*g
        if b>H-2*g and a>H*.6:continue   # only the feet are in the picture
        h[t]=(b-a)/size if a>hip-.03*size else 1.   # lying is below where the hips used to be
    ok=np.isfinite(h)
    if ok.sum()<4:return px,nw,np.zeros(T)
    h=np.interp(np.arange(T),np.where(ok)[0],h[ok]);h=np.array([np.median(h[max(0,t-3):t+4]) for t in range(T)]);L=soft(np.clip((.42-h)/.1,0,1),.2*fps)
    for a,b in runs(L>.5):
        if b-a<.2*fps:L[a:b]=0
    if L.max()<.5:return px,nw,np.zeros(T)
    for a,b in runs(L<.97):   # nobody gets up and lies down again in half a second: that is a bad outline
        if a>0 and b<T and b-a<.6*fps:L[a:b]=1
    px,nw=px.copy(),nw.copy();hc=nw[:,[23,24]].mean(1);sc=nw[:,[11,12]].mean(1);v=unit(sc-hc);n=max(3,int(.3*fps));flat=lambda q:unit(q*[1,0,1]);pc=px[:,[23,24]].mean(1);ppm=size/3.4/np.median(np.linalg.norm(sc-hc,axis=1))
    for a,b in runs(L>.02):
        k=a+int(np.argmax(L[a:b]>.35));w=v[max(0,k-n):k+1];w=w[np.linalg.norm(w[:,[0,2]],axis=1)>.12]
        way=flat((w if len(w) else v[a:b]).mean(0));tgt=unit(way+np.array([0,-.05,0]))
        ax0=np.cross(tgt,[0,1,0]);ax0/=np.linalg.norm(ax0);sg=sum(ax0@(nw[t,l]-nw[t,r]) for t in range(max(0,k-n),k+1) for l,r in((11,12),(23,24)));ax0=ax0 if sg>0 else -ax0   # back stays back, belly stays belly
        for t in range(a,b):
            c=v[t];x=np.cross(c,tgt);s=np.linalg.norm(x);an=np.arctan2(s,c@tgt)*L[t]
            if s<1e-4:continue
            x/=s;K=np.array([[0,-x[2],x[1]],[x[2],0,-x[0]],[-x[1],x[0],0]]);R=np.eye(3)+np.sin(an)*K+(1-np.cos(an))*K@K;now=R@c
            for l,r in((11,12),(23,24)):   # on the back or the belly: shoulders and hips lie level
                d=nw[t,l]-nw[t,r];d=R@d if l==11 else d;wd=np.linalg.norm(d);ax=ax0;e=unit(d/wd*(1-L[t])+ax*L[t]*(1.6 if d@ax<0 else 1));e=unit(e-now*(e@now));mid=(nw[t,l]+nw[t,r])/2;mid=hc[t]+R@(mid-hc[t]) if l==11 else mid
                if l==11:up_=[j for j in range(23)];nw[t,up_]=hc[t]+(nw[t,up_]-hc[t])@R.T
                move={l:mid+e*wd/2-nw[t,l],r:mid-e*wd/2-nw[t,r]}
                for q,dv in move.items():
                    for j in ((q,q+2,q+4,q+6,q+8,q+10) if l==11 else (q,q+2,q+4,q+6,q+8)):nw[t,j]+=dv
            for s_,e_,h_,rest in((11,13,15,(17,19,21)),(12,14,16,(18,20,22))):   # arms lie on the floor too, they are not held up
                for p_,q_,more in((s_,e_,(h_,*rest)),(e_,h_,rest)):
                    d=nw[t,q_]-nw[t,p_];l=np.linalg.norm(d);u_=d/l;y=max(u_[1],-.12);f=unit(u_*[1,0,1]+ax0*(.3 if s_==11 else -.3)*[1,0,1])*np.sqrt(max(1-y*y,0));f[1]=y;nd=unit(u_*(1-L[t])+f*L[t])*l;dv=nd-d
                    for j in(q_,*more):nw[t,j]+=dv
            for j in range(23):px[t,j]=px[t,j]*(1-L[t])+(pc[t]+(nw[t,j,:2]-hc[t,:2])*ppm)*L[t]
    return px,nw,L
def follow(px,nw,st,cf,size,W,H,fps,masks,others=()):
    """px, nw, st: the rig after hidden bones were filled in. Returns the same with hidden legs laid along the outline, and how well the outline backs each of them."""
    M,g=unpack(masks,W,H);O=[unpack(o,W,H)[0] for o in others];T=len(px);px,nw=px.copy(),nw.copy();back=np.zeros((T,2));Z=size
    if sum(m is not None for m in M)<4:return px,nw,back
    px,nw,flat_=fallen(px,nw,st,size,W,H,fps,M,O,g)
    for t in range(T):   # lying at someone's feet: the feet are not his
        if flat_[t]>.3 and M[t] is not None:
            for o in O:
                if o[t] is not None:q=np.pad(o[t],2);M[t]=M[t]&~np.any([np.roll(q,(j,i),(0,1)) for i in(-2,0,2) for j in(-2,0,2)],0)[2:-2,2:-2]
    h,w=next(m for m in M if m is not None).shape;Y,X=np.mgrid[0:h,0:w];G=np.stack([(X+.5)*g,(Y+.5)*g],-1).reshape(-1,2)
    tr=(px[:,11]+px[:,12]-px[:,23]-px[:,24])/2;tn=(nw[:,11]+nw[:,12]-nw[:,23]-nw[:,24])/2;s=soft(np.linalg.norm(tr,axis=1)/np.maximum(np.linalg.norm(tn[:,:2],axis=1),.6*np.median(np.linalg.norm(tn,axis=1))),fps)
    fx=soft((nw[:,0]-(nw[:,7]+nw[:,8])/2)[:,0]/np.maximum(np.linalg.norm(nw[:,0]-(nw[:,7]+nw[:,8])/2,axis=1),1e-6),.4*fps);lie=soft((np.abs(tr[:,0])>1.2*np.abs(tr[:,1])).astype(float),.3*fps)>.4;Un=np.stack([np.sin(A_)*R_,np.cos(A_)*R_],1)
    for hp,kn,an,ft in LEGS:   # a leg that shows up for a moment between hidden stretches, and lies on the other person instead of on this one, is the other person's
        up=(st[:,kn]==0)|(st[:,an]==0)
        for a,b in runs(up):
            if a==0 or b==T or b-a>.45*fps:continue
            bad=0
            for t in range(a,b):
                if M[t] is None or not any(m[t] is not None for m in O):continue
                u=np.linspace(.3,1,6)[:,None];ix=(np.r_[px[t,hp]+(px[t,kn]-px[t,hp])*u,px[t,kn]+(px[t,an]-px[t,kn])*np.linspace(.1,.9,6)[:,None]]/g).astype(int);ix=ix[(ix[:,0]>1)&(ix[:,0]<w-2)&(ix[:,1]>1)&(ix[:,1]<h-2)]
                if len(ix)<6:continue
                own=np.any([M[t][ix[:,1]+j,ix[:,0]+i] for i in(-1,0,1) for j in(-1,0,1)],0);ot=np.any([m[t][ix[:,1],ix[:,0]] for m in O if m[t] is not None],0);bad=max(bad,(ot&~own).mean())
            if bad>.3:st[a:b,[kn,an,*ft]]=1
    for q,(hp,kn,an,ft) in enumerate(LEGS):
        o_=LEGS[1-q];hidK=st[:,kn]>0;hidA=st[:,an]>0
        if not hidA.any():continue
        L1=np.median(np.linalg.norm(nw[:,kn]-nw[:,hp],axis=1))*s;L2=np.median(np.linalg.norm(nw[:,an]-nw[:,kn],axis=1))*s;rel=nw[:,ft]-nw[:,[an]];relp=px[:,ft]-px[:,[an]];ang0=[np.arctan2(*(px[:,b]-px[:,a]).T) for a,b in((hp,kn),(kn,an))];U=np.full((T,len(A_)),.0);sup=np.zeros(T)
        def look(t,p,L,free,other):   # every direction and length from p: how much falls outside the body, how much of the unexplained outline it covers
            k=np.linspace(.25,1,7);pt=p+Un[:,None]*L*k[None,:,None];ix=(pt/g).astype(int);inn=(ix[...,0]>=0)&(ix[...,0]<w)&(ix[...,1]>=0)&(ix[...,1]<h);cx,cy=np.clip(ix[...,0],0,w-1),np.clip(ix[...,1],0,h-1);m=M[t][cy,cx];oc=other[cy,cx]
            out=(inn&~m)*np.where(oc,.25,1.);c=1.3*out.mean(1);n=len(free);got=0
            if n>6:
                d=np.stack([seg(free,p,e)<.062*Z for e in p+Un*L]);cv=d.sum(1)/max(n,.05*Z*.35*Z/g/g);c=c-1.6*cv;got=n
            return c,got,out.mean(1)
        def tubes(t,extra=()):
            near=np.abs(G-(px[t,23]+px[t,24])/2).max(1)<1.05*Z*.62;f=M[t].reshape(-1)&near;P=G[f];ok=np.ones(len(P),bool);hc=(px[t,23]+px[t,24])/2
            for a,b,r in((11,23,.09),(12,24,.09),(11,24,.09),(12,23,.09),(23,24,.085),(13,15,.05),(14,16,.05),(11,13,.055),(12,14,.055)):ok&=seg(P,px[t,a],px[t,b])>r*Z
            if st[t,o_[1]]==0:ok&=seg(P,px[t,o_[0]],px[t,o_[1]])>.075*Z
            if st[t,o_[2]]==0:ok&=(seg(P,px[t,o_[1]],px[t,o_[2]])>.055*Z)&(seg(P,px[t,o_[2]],px[t,o_[3][1]])>.05*Z)
            if flat_[t]>.3 and q==1 and st[t,o_[1]]>0:ok&=(seg(P,px[t,o_[0]],px[t,o_[1]])>.06*Z)&(seg(P,px[t,o_[1]],px[t,o_[2]])>.05*Z)   # two hidden legs do not share one outline
            for m in O:
                if m[t] is not None and len(P):e=(P/g).astype(int);ok&=~m[t][np.clip(e[:,1],0,h-1),np.clip(e[:,0],0,w-1)]
            for a,b,r in extra:ok&=seg(P,a,b)>r*Z
            if not lie[t]:ok&=P[:,1]>hc[1]
            return P[ok]
        def oth(t):
            r=np.zeros((h,w),bool)
            for m in O:
                if m[t] is not None:r|=m[t]
            return r&~M[t]
        dA=lambda a,b:np.abs((a-b+np.pi)%(2*np.pi)-np.pi)
        # nobody stands on nothing: with one foot planted to one side of the hips, the other is on the other side; with one foot in the air, the other is under them
        hx=px[:,hp,0]*.5+px[:,o_[0],0]*.5;reach=np.clip(((px[:,o_[2],1]-px[:,o_[0],1])/np.maximum(L1+L2,1e-6)-.6)/.2,0,1);bal=hx-soft((px[:,o_[2],0]-hx)*reach,.2*fps);kb=((st[:,o_[2]]==0)&~lie).astype(float)*BAL
        for t in range(T):
            U[t]+=.75*(1-R_)   # a short thigh means it points at the camera: only when the outline insists
            if not hidK[t]:r0=np.clip(np.linalg.norm(px[t,kn]-px[t,hp])/L1[t],.4,1);U[t]+=6*(np.minimum(dA(A_,ang0[0][t]),1.)/.2)**2*.3+1.5*np.abs(R_-r0);continue
            U[t]+=kb[t]*np.clip(np.abs(px[t,hp,0]+Un[:,0]*L1[t]-hx[t]-.5*(bal[t]-hx[t]))/(.12*Z)-.3,0,2)
            if M[t] is None:continue
            c,n,_=look(t,px[t,hp],L1[t],tubes(t),oth(t));U[t]+=c;sup[t]=n
        a1,r1=best_path(U,np.radians(9)*30/fps,.12);n_=.12*fps;a1=soft(a1,n_);r1=soft(r1,n_);d1=np.stack([np.sin(a1)*r1,np.cos(a1)*r1],1);K=px[:,hp]+d1*L1[:,None];ez=np.clip(soft(hidK.astype(float),.14*fps)*1.6-.3,0,1)*hidK
        z1=np.sign(np.where(hidK,soft((nw[:,kn]-nw[:,hp])[:,2],.5*fps),(nw[:,kn]-nw[:,hp])[:,2])+1e-6);newK=np.where(hidK[:,None],px[:,kn]*(1-ez[:,None])+K*ez[:,None],px[:,kn])
        U=np.zeros((T,len(A_)));floor=px[:,o_[2],1]
        for t in range(T):
            U[t]+=.4*(1-R_)
            if not hidA[t] and not hidK[t]:r0=np.clip(np.linalg.norm(px[t,an]-px[t,kn])/L2[t],.4,1);U[t]+=6*(np.minimum(dA(A_,ang0[1][t]),1.)/.2)**2*.3+1.5*np.abs(R_-r0);continue
            bend=A_-a1[t]   # a knee bends one way: the calf goes back, away from where the face looks
            if abs(fx[t])>.35 and not lie[t]:U[t]+=.9*np.clip(np.sign(fx[t])*bend/np.radians(35)-.15,0,1.5)
            if not lie[t]:U[t]+=.35*np.clip(np.abs(newK[t,1]+L2[t]*R_*np.cos(A_)-floor[t]+.02*Z)/(.09*Z)-.4,0,2.5)*(st[t,o_[2]]<2)
            U[t]+=kb[t]*np.clip(np.abs(newK[t,0]+Un[:,0]*L2[t]-bal[t])/(.15*Z)-.3,0,2.5)
            if M[t] is None:continue
            c,n,_=look(t,newK[t],L2[t],tubes(t,((px[t,hp],newK[t],.075),)),oth(t));U[t]+=c
        a2,r2=best_path(U,np.radians(10)*30/fps,.12);a2=soft(a2,n_);r2=soft(r2,n_);d2=np.stack([np.sin(a2)*r2,np.cos(a2)*r2],1);e2=np.clip(soft(hidA.astype(float),.14*fps)*1.6-.3,0,1)*hidA
        l1=np.linalg.norm(nw[:,kn]-nw[:,hp],axis=1);l2=np.linalg.norm(nw[:,an]-nw[:,kn],axis=1);v1=np.c_[d1,z1*np.sqrt(np.maximum(1-r1**2,0))];o1=(nw[:,kn]-nw[:,hp])/l1[:,None];o2=(nw[:,an]-nw[:,kn])/l2[:,None];z2=np.sign(soft(o2[:,2],.5*fps)+1e-6);v2=np.c_[d2,z2*np.sqrt(np.maximum(1-r2**2,0))]
        un=lambda v:v/(np.linalg.norm(v,axis=1,keepdims=True)+1e-9);n1=un(o1*(1-ez[:,None])+v1*ez[:,None]);n2=un(o2*(1-e2[:,None])+v2*e2[:,None]);op2=px[:,an]-px[:,kn]
        nw[:,kn]=nw[:,hp]+n1*l1[:,None];nw[:,an]=nw[:,kn]+n2*l2[:,None];px[:,kn]=newK;px[:,an]=np.where(hidA[:,None],newK+op2*(1-e2[:,None])+d2*L2[:,None]*e2[:,None],px[:,an])
        for a,b in runs(flat_>.5):   # down and still: legs we lose sight of stay how we last saw them, they do not wander off along someone else's
            own=[t for t in range(a,b) if st[t,kn]==0 and st[t,an]==0 and M[t] is not None and all(0<=px[t,j,0]<W and 0<=px[t,j,1]<H and M[t][max(0,int(px[t,j,1]/g)-3):int(px[t,j,1]/g)+4,max(0,int(px[t,j,0]/g)-3):int(px[t,j,0]/g)+4].any() for j in(kn,an))]
            if not own:continue
            u1,u2=[unit(np.mean([nw[t,j]-nw[t,i] for t in own[-5:]],0)) for i,j in((hp,kn),(kn,an))];e=np.zeros(T);e[own[-1]+1:b]=1;e=soft(e,.2*fps)*(np.arange(T)>=a)*(np.arange(T)<b)
            if b==T:e[own[-1]+1:]=np.maximum(e[own[-1]+1:],np.minimum(1,np.arange(1,T-own[-1])/(.2*fps)))
            e=e[:,None];d1_,d2_=[unit(unit(nw[:,j]-nw[:,i])*(1-e)+u*e) for i,j,u in((hp,kn,u1),(kn,an,u2))];f=e[:,0]>.01;nw[f,kn]=(nw[:,hp]+d1_*l1[:,None])[f];nw[f,an]=(nw[:,kn]+d2_*l2[:,None])[f]
            q1=px[:,hp]+(nw[:,kn]-nw[:,hp])[:,:2]*s[:,None];q2=q1+(nw[:,an]-nw[:,kn])[:,:2]*s[:,None];px[:,kn]=px[:,kn]*(1-e)+q1*e;px[:,an]=px[:,an]*(1-e)+q2*e;st[own[-1]+1:b,[[kn],[an],*[[j] for j in ft]]]=1
        for i,j in enumerate(ft):nw[:,j]=nw[:,an]+rel[:,i];px[:,j]=px[:,an]+relp[:,i]
        back[:,q]=np.clip(sup/(.05*Z*.35*Z/g/g),0,1)*hidK
    for hp,kn,an,ft in LEGS:   # what was guessed has to be a leg a body can make
        h=soft((st[:,kn]>0).astype(float),.12*fps)*(st[:,kn]>0);k,_=knees(nw[:,hp],nw[:,kn],nw[:,an],nw[:,23],nw[:,24],(nw[:,11]+nw[:,12])/2,np.ones(T));mv=(k-nw[:,kn])*h[:,None];nw[:,kn]+=mv;px[:,kn]+=mv[:,:2]*s[:,None]
    return px,nw,back
