"""From several looks per frame to one steady body. Looks at the whole clip at once: picks the most believable path through the
looks, keeps left and right apart, trusts each joint as much as the tracker does, and says which joints were seen and which are estimates."""
import numpy as np
SW=np.array([0,4,5,6,1,2,3,8,7,10,9,12,11,14,13,16,15,18,17,20,19,22,21,24,23,26,25,28,27,30,29,32,31])
TR=[11,12,23,24];HEAD=list(range(11))
LEG=dict(top=(23,24),mid=(25,26),end=(27,28),extra=((29,31),(30,32)));ARM=dict(top=(11,12),mid=(13,14),end=(15,16),extra=((17,19,21),(18,20,22)))
u=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
def viterbi(U,pair):
    """U: per frame a vector of costs. pair(t): cost matrix from the states of frame t-1 to those of t."""
    C=U[0];B=[]
    for t in range(1,len(U)):
        M=C[:,None]+pair(t);b=M.argmin(0);B.append(b);C=M[b,np.arange(M.shape[1])]+U[t]
    p=[int(C.argmin())]
    for b in B[::-1]:p.append(int(b[p[-1]]))
    return p[::-1]
def local(x,w,fps,base,need,wide=1.2):
    """Smooth x (T,d) with weights w (T): a short window that keeps peaks where the joint was seen well, a longer one where it was not."""
    T=len(x);out=np.empty_like(x);t=np.arange(T)
    for i in range(T):
        h=base[i]*fps/2
        while 1:
            H=int(np.ceil(h));a,b=max(0,i-H),min(T,i+H+1);d=(t[a:b]-i)/(h+1);k=np.clip(1-d*d,0,1)**2*w[a:b];s=k.sum()
            if s>=need*min(1,(b-a)/(2*H+1)+.25) or h>=wide*fps:break
            h*=1.5
        X=x[a:b];deg=2 if h<=base[i]*fps/2*1.01 and (k>.05).sum()>4 else 1 if (k>.02).sum()>3 and h<.5*fps else 0
        if s<1e-6:out[i]=x[i];continue
        V=np.vander(d,deg+1,increasing=True);A=(V*k[:,None]).T@V+1e-6*np.diag([0]+[1]*deg);out[i]=np.linalg.solve(A,(V*k[:,None]).T@X)[0]
    return out
def path(L,W,H):
    """L[t]: list of looks (px 33x2, world 33x3, vis 33). Returns px, world, conf (T,33) and which frames had nobody."""
    T=len(L);have=[t for t in range(T) if L[t]];N=len(have);C=[L[t] for t in have]
    P=[np.array([c['px'] for c in f]) for f in C];Q=[np.array([c['world']-c['world'][[23,24]].mean(0) for c in f]) for f in C];V=[np.array([c['vis'] for c in f]) for f in C]
    tl=lambda p:np.linalg.norm((p[...,11,:]+p[...,12,:]-p[...,23,:]-p[...,24,:])/2,axis=-1);size=np.median([np.median(tl(p)) for p in P])*3.4
    gap=np.array([1]+[have[i]-have[i-1] for i in range(1,N)])
    both=lambda a:np.concatenate([a,a[:,SW]]);P2,Q2,V2=[[both(a) for a in X] for X in(P,Q,V)]
    # trunk: which look, and is it turned left for right
    U=[]
    for p,v,q in zip(P2,V2,Q2):
        n=len(p)//2;m=np.median(p[:n][:,TR],0) if n>2 else p[0][TR];away=np.minimum(np.linalg.norm(np.sort(p[:,TR],axis=1)-np.sort(m,axis=0),axis=2).mean(1),np.inf)/size
        U.append(.8*(1-v[:,TR].mean(1))+1.5*np.minimum(away,.4)+.5*np.abs(np.log(np.maximum(tl(p),1)/(size/3.4))).clip(0,.8)+np.r_[np.zeros(n),np.full(n,.25)])
    def pt(i):
        a,b=P2[i-1][:,None][:,:,TR],P2[i][None][:,:,TR];d=np.linalg.norm(a-b,axis=3).mean(2)/size/gap[i]**.5;tw=0
        for x,y in((11,12),(23,24)):
            e,f=[u((r[:,x]-r[:,y])[:,[0,2]]) for r in(Q2[i-1],Q2[i])];tw=tw+(1-(e@f.T))*.5
        return 3*np.minimum(d,.5)+tw*1.2/gap[i]**.5
    best=viterbi(U,pt);px=np.stack([P2[i][b] for i,b in enumerate(best)]);wo=np.stack([Q2[i][b] for i,b in enumerate(best)]);cf=np.stack([V2[i][b] for i,b in enumerate(best)])
    def agree(i,cur,cq,J):   # average the looks that say the same thing, in depth as well
        d=np.linalg.norm(P2[i][:,J]-cur[J],axis=2).max(1)/size;k=d<.05
        if J is TR:
            for x,y in((11,12),(23,24),(3,6)):k&=((Q2[i][:,x]-Q2[i][:,y])*(cq[x]-cq[y])).sum(1)>.5*((cq[x]-cq[y])**2).sum()
        else:k&=np.linalg.norm(Q2[i][:,J]-cq[J],axis=2).max(1)<.2
        w=(V2[i][:,J].mean(1)+.05)*k;return k,w/w.sum() if w.sum()>0 else None
    for i in range(N):
        k,w=agree(i,px[i],wo[i],TR)
        if w is not None:J=HEAD+TR;px[i][J]=np.tensordot(w,P2[i][:,J],1);wo[i][J]=np.tensordot(w,Q2[i][:,J],1);cf[i][J]=np.tensordot(w,V2[i][:,J],1)
    # legs, then arms: each pair picks its own look, as long as it hangs from the trunk
    for S in(LEG,ARM):
        (a,b),(c,d),(e,f)=S['top'],S['mid'],S['end'];J=[c,d,e,f];X=[j for s in S['extra'] for j in s];U=[]
        for i in range(N):
            p,v,q=P2[i],V2[i],Q2[i];hang=np.linalg.norm(p[:,[a,b]]-px[i][[a,b]],axis=2).mean(1)/size;near=(np.linalg.norm(p[:,c]-p[:,d],axis=1)+np.linalg.norm(p[:,e]-p[:,f],axis=1))/size
            seen=np.minimum(v[:,J],.9);n=len(p)//2;U.append(1.6*(1-seen.mean(1))+2.5*np.minimum(hang,.4)+(.5*np.clip(1-near/.09,0,1) if S is LEG else 0)+4*sum(np.clip(np.linalg.norm(p[:,x]-p[:,y],axis=1)/size-(.29 if S is LEG else .21),0,.2) for x,y in((a,c),(b,d),(c,e),(d,f)))+.02*np.r_[np.zeros(n),np.ones(n)])
        def pl(i):
            t=0
            for j,w in((c,1.),(d,1.),(e,1.),(f,1.)):
                x=P2[i-1][:,j]-P2[i-1][:,[a,b]].mean(1);y=P2[i][:,j]-P2[i][:,[a,b]].mean(1);m=np.linalg.norm(x[:,None]-y[None],axis=2)/size;s=np.sqrt(V2[i-1][:,j][:,None]*V2[i][:,j][None]);z=np.abs(Q2[i-1][:,j,2][:,None]-Q2[i][:,j,2][None]);t=t+(.25+s)*(np.minimum(m,.35)*2.2+np.minimum(z,.5)*.5)
            return t/gap[i]**.5
        b2=viterbi(U,pl)
        for i,k0 in enumerate(b2):
            cur=P2[i][k0];k,w=agree(i,cur,Q2[i][k0],J)
            for r,side in((0,S['extra'][0]),(1,S['extra'][1])):
                h=S['top'][r];K=[S['mid'][r],S['end'][r],*side]
                if w is None:pp,qq,vv=P2[i][k0],Q2[i][k0]-Q2[i][k0][h],V2[i][k0]
                else:pp=np.tensordot(w,P2[i],1);qq=np.tensordot(w,Q2[i]-Q2[i][:,[h]],1);vv=np.tensordot(w,V2[i],1)
                px[i][K]=pp[K];wo[i][K]=wo[i][h]+qq[K];cf[i][K]=vv[K]
    t=np.arange(T);full=lambda x:np.stack([np.interp(t,have,y) for y in x.reshape(N,-1).T],1).reshape((T,)+x.shape[1:]);PX,WO,CF=full(px),full(wo),full(cf);miss=np.ones(T,bool);miss[have]=False;CF[miss]=0
    return PX,WO,CF,miss,size
LOW=.12;JUMP=.2;LO=1.;HI=1.;NEED=1.;ZL=1.3
def steady(px,wo,cf,size,W,H,fps):
    """Confidence-weighted smoothing. Limbs are smoothed relative to the joint they hang from, so a shaky trunk does not shake them."""
    T=len(px);m=.01*W;out=(px[...,0]<m)|(px[...,0]>W-m)|(px[...,1]<m)|(px[...,1]>H-m);w=np.clip((cf-.05)/.5,0,1)*(1-LOW)+LOW;w[out]*=.15
    # a joint that jumps away for a frame or two and comes back was a misread
    p=np.pad(px,[(3,3),(0,0),(0,0)],mode='edge');med=np.median(np.stack([p[i:i+T] for i in range(7)]),0);w=w*np.where(np.linalg.norm(px-med,axis=2)>JUMP*size,.08,1)
    par={13:11,14:12,15:13,16:14,25:23,26:24,27:25,28:26,17:15,19:15,21:15,18:16,20:16,22:16,29:27,31:27,30:28,32:28};nx,nw=px.copy(),wo.copy();c2=(px[:,TR]).mean(1);cw=wo[:,TR].mean(1)
    def run(x,ww,lo,hi,need):
        k=np.ones(5)/5;q=np.pad(x,[(2,2),(0,0)],mode='edge');q=np.stack([np.convolve(y,k,'valid') for y in q.T],1);sp=np.linalg.norm(np.gradient(q,axis=0),axis=1)*fps;r=max(1,int(.08*fps));e=np.pad(sp,r,mode='edge');sp=np.array([e[i:i+2*r+1].max() for i in range(T)]);f=np.clip((sp-.25)/.9,0,1)  # body heights a second
        return local(x,ww,fps,HI*hi*(1-f)+LO*lo*f,need*NEED)
    base=run(c2/size,w[:,TR].mean(1),.2,.4,1.2)*size
    for j in HEAD+TR:
        nx[:,j]=base+run((px[:,j]-c2)/size,w[:,j],.24,.5,1.4)*size;nw[:,j]=run(wo[:,j]-cw,w[:,j],.3,.6,1.8)
    for j in(13,14,25,26,15,16,27,28,17,19,21,18,20,22,29,31,30,32):
        q=par[j];s=np.minimum(w[:,j],w[:,q]);z=np.concatenate([(px[:,j]-px[:,q])/size,wo[:,j]-wo[:,q]],1)
        a=run(z[:,:2],s,.2,.5,1.2);b=run(z[:,2:],s,.26*ZL,.55*ZL,1.5);nx[:,j]=nx[:,q]+a*size;nw[:,j]=nw[:,q]+b
    state=np.where(out,2,np.where(cf<.35,1,0));return nx,nw,state   # 0 seen, 1 hidden and estimated, 2 outside the picture

def face(wo,cf,fps):
    """Which way the head points, from ears, eyes and nose together. Returns left and forward directions, steadied; a glance that no neighbour supports is ignored."""
    T=len(wo);x=u(u(wo[:,7]-wo[:,8])+u(wo[:,3]-wo[:,6]));f=wo[:,0]-(wo[:,7]+wo[:,8])/2;f=u(f-(f*x).sum(1,keepdims=True)*x);c=cf[:,[0,2,5,7,8]].mean(1);w=np.clip((c-.1)/.6,.02,1)
    r=max(2,int(.25*fps))
    for v in(x,f):
        p=np.pad(v,[(r,r),(0,0)],mode='edge');pw=np.pad(w,r,mode='edge');m=u(np.array([(p[i:i+2*r+1]*pw[i:i+2*r+1,None]).sum(0) for i in range(T)]));w=w*np.clip(((v*m).sum(1)-.35)/.4,.01,1)
    b=np.full(T,.4);x=u(local(x,w,fps,b,2.5,1.5));f=local(f,w,fps,b,2.5,1.5);f=u(f-(f*x).sum(1,keepdims=True)*x);return x,f
