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
    need=np.broadcast_to(need,(len(x),))
    return _local(x,w,fps,base,need,wide)
def _local(x,w,fps,base,need,wide):
    """Smooth x (T,d) with weights w (T): a short window that keeps peaks where the joint was seen well, a longer one where it was not."""
    T=len(x);out=np.empty_like(x);t=np.arange(T)
    for i in range(T):
        h=base[i]*fps/2
        while 1:
            H=int(np.ceil(h));a,b=max(0,i-H),min(T,i+H+1);d=(t[a:b]-i)/(h+1);k=np.clip(1-d*d,0,1)**2*w[a:b];s=k.sum()
            if s>=need[i]*min(1,(b-a)/(2*H+1)+.25) or h>=wide*fps:break
            h*=1.5
        X=x[a:b];deg=2 if h<=base[i]*fps/2*1.01 and (k>.05).sum()>4 else 1 if (k>.02).sum()>3 and h<.5*fps else 0
        if s<1e-6:out[i]=x[i];continue
        V=np.vander(d,deg+1,increasing=True);A=(V*k[:,None]).T@V+1e-6*np.diag([0]+[1]*deg);out[i]=np.linalg.solve(A,(V*k[:,None]).T@X)[0]
    return out
def untangle(LL,fps):
    """People who trade place and facing from one moment to the next did not move that fast: the tracking changed bodies. LL: per person, per frame, looks (px 33x3 or 33x2, world).
    Returns [(frame, a, b)]: from that frame on a and b must be traded back."""
    n=len(LL);T=len(LL[0]);X=np.full((n,T,5),np.nan)
    for k,L in enumerate(LL):
        for t,f in enumerate(L):
            if not f:continue
            p=np.median([np.array(q['px'],float)[TR,:2] for q in f],0);w=np.median([np.array(q['world'],float)[TR] for q in f],0);d=(w[0]+w[2]-w[1]-w[3])[[0,2]];d=d/(np.linalg.norm(d)+1e-6);z=np.linalg.norm((p[0]+p[1]-p[2]-p[3])/2);X[k,t]=[*p.mean(0),z,*d]
    size=np.array([np.nanmedian(x[:,2])*3.4 if np.isfinite(x[:,2]).any() else 1 for x in X]);far=int(.7*fps);out=[]
    def end(k,t,step):   # where someone was in the last (next) few frames they were seen, carried on with their own speed
        i=[u for u in (range(t-1,max(-1,t-1-far),-1) if step<0 else range(t,min(T,t+far))) if np.isfinite(X[k,u,0])][:max(5,int(.2*fps))]
        if len(i)<4:return None
        i=np.array(i);Y=X[k,i];v=[np.polyfit(i,Y[:,c],1)[0] for c in(0,1)];gap=t-i.mean();m=np.median(Y[:,:2],0)+np.clip(v,-.02*size[k],.02*size[k])*gap*.6;f=np.median(Y[:,3:],0);return m,f/(np.linalg.norm(f)+1e-6),np.median(Y[:,2])
    def dist(p,q,z):return np.linalg.norm(p[0]-q[0])/z+.18*(1-p[1]@q[1])+.25*abs(np.log(p[2]/q[2]))
    for _ in range(8):
        best=(0,)
        for a in range(n):
            for b in range(a+1,n):
                z=(size[a]+size[b])/2
                for t in range(4,T-4):
                    E=[end(a,t,-1),end(b,t,-1),end(a,t,1),end(b,t,1)]
                    if any(e is None for e in E):continue
                    g=dist(E[0],E[2],z)+dist(E[1],E[3],z)-dist(E[0],E[3],z)-dist(E[1],E[2],z)
                    if g>max(.3,best[0]):best=(g,t,a,b)
        if len(best)<2:break
        _,t,a,b=best;out.append((int(t),a,b));X[[a,b],t:]=X[[b,a],t:]
    return sorted(out)
YA=np.radians(np.arange(-180,180,5.));KICK=1.
def turning(L,px,wo,cf,size,fps):
    """How far hips and shoulders are turned, over the whole clip. The width they have in the picture says how far, not which way; the looks vote on which way;
    and a body turns on, it does not jump. The average of the looks alone flattens a fast turn, as in a round kick."""
    T=len(px);wo=wo.copy();k=np.median(np.linalg.norm((wo[:,11]+wo[:,12]-wo[:,23]-wo[:,24])/2,axis=1));ppm=size/3.4/max(k,.2);D=np.abs((YA[:,None]-YA[None]+np.pi)%(2*np.pi)-np.pi);S=(D/np.radians(15*30/fps))**2*.5;df=lambda a,b:np.abs((a-b+np.pi)%(2*np.pi)-np.pi);yaw=lambda v:np.arctan2(v[...,2],v[...,0])
    for a,b in((23,24),(11,12)):
        w3=np.median(np.linalg.norm(wo[:,a]-wo[:,b],axis=1))*ppm;U=np.zeros((T,len(YA)))
        for t in range(T):
            sep=px[t,a,0]-px[t,b,0];c=min(cf[t,a],cf[t,b]);U[t]+=c*.7*np.minimum(((w3*np.cos(YA)-sep)/(.17*w3))**2,4)
            v=[yaw(q['world'][a]-q['world'][b]) for q in L[t] if np.linalg.norm(q['px'][[a,b],:2]-px[t,[a,b]],axis=1).max()<.09*size]+[yaw(wo[t,a]-wo[t,b])]
            E=np.minimum((df(YA[:,None],np.array(v)[None])/np.radians(24))**2,2.5);U[t]+=.6*E.min(1)+.4*E.mean(1)
            if a==23 and KICK:   # a leg thrown out high takes its hip along
                for h,kn,an,sg in((23,25,27,1),(24,26,28,-1)):
                    th=wo[t,kn]-wo[t,h];th/=np.linalg.norm(th)+1e-9;up=np.clip((.75-th[1])/.4,0,1)*min(cf[t,kn],cf[t,an])
                    if up>0:e=wo[t,an]-wo[t,h];U[t]+=KICK*up*(1-sg*np.cos(YA-yaw(e)))
        C=U[0].copy();B=[]
        for t in range(1,T):x=C[None]+S;i=x.argmin(1);B.append(i);C=x.min(1)+U[t]
        j=int(C.argmin());o=[j]
        for i in B[::-1]:j=int(i[j]);o.append(j)
        y=np.unwrap(YA[np.array(o[::-1])]);n=max(3,int(.1*fps)|1);y=np.convolve(np.pad(y,n//2,mode='edge'),np.ones(n)/n,'valid')
        v=wo[:,a]-wo[:,b];d=(y-yaw(v)+np.pi)%(2*np.pi)-np.pi;m=(wo[:,a]+wo[:,b])/2;cs,sn=np.cos(d),np.sin(d);r=np.stack([cs*v[:,0]-sn*v[:,2],v[:,1],sn*v[:,0]+cs*v[:,2]],1)
        for q,z,kids in((a,.5,range(a+2,(33 if a==23 else 23),2)),(b,-.5,range(b+2,(33 if a==23 else 23),2))):
            mv=m+r*z-wo[:,q];wo[:,q]+=mv
            for j in kids:wo[:,j]+=mv
    return wo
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
            hi=float(np.minimum.reduce([v[:,j] for j in J]).max());own=np.minimum.reduce([v[:,j] for j in J])
            if hi>.75:U[-1]=U[-1]+1.1*(hi-own)   # one look is sure of the whole limb: the doubtful ones count for less
            if S is LEG:   # one look clearly sees the other foot somewhere else: then 'both legs in one place' is the mistake, however many looks say it
                sep=np.linalg.norm(p[:,e]-p[:,f],axis=1)/size;sure=np.minimum(v[:,e],v[:,f]);U[-1]=U[-1]+1.3*float((sure*np.clip((sep-.2)/.15,0,1)).max())*np.clip(1-sep/.16,0,1)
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
def nodrop(px,wo,cf,size,fps):
    """A foot that is up, reads as standing next to the other foot for a moment, and is up again never came down: no foot is that fast. Those readings are the pose model's habit of drawing both legs on the one it sees. Bridge them."""
    T=len(px);n=max(2,int(.3*fps));rel=np.stack([px[:,27]-px[:,23],px[:,28]-px[:,24]],1)/size;sep=np.linalg.norm(px[:,27]-px[:,28],axis=1)/size;m=sep<.17;t=0
    while t<T:
        if not m[t]:t+=1;continue
        b=t
        while b<T and m[b]:b+=1
        a=t;t=b
        if a<1 or b>=T or b-a>n or min(sep[a-1],sep[b])<.24:continue
        k=((np.arange(a,b)-a+1)/(b-a+1))[:,None];g=[]
        for i in(0,1):e=rel[a-1,i]*(1-k)+rel[b,i]*k;g.append(np.linalg.norm(rel[a:b,i]-e,axis=1).max())
        i=int(np.argmax(g));stay=np.linalg.norm(rel[a-1,1-i]-rel[b,1-i])
        if g[i]<.16 or g[i]<1.6*g[1-i] or np.linalg.norm(rel[a-1,i]-rel[b,i])>.75*(g[i]+.1):continue
        h=(23,24)[i]
        for j in((25,27,29,31),(26,28,30,32))[i]:
            for X in(px,wo):X[a:b,j]=X[a:b,h]+(X[a-1,j]-X[a-1,h])*(1-k)+(X[b,j]-X[b,h])*k
            cf[a:b,j]=np.minimum(cf[a:b,j],.4)
    return px,wo,cf
LOW=.12;JUMP=.2;LO=1.;HI=1.;NEED=1.;ZL=1.3;MED=2;AR=1.;SPAN=5;NF=1.;CO=(.8,.2);FT=(1.,.6)
def steady(px,wo,cf,size,W,H,fps):
    """Confidence-weighted smoothing. Limbs are smoothed relative to the joint they hang from, so a shaky trunk does not shake them."""
    T=len(px);m=.01*W;out=(px[...,0]<m)|(px[...,0]>W-m)|(px[...,1]<m)|(px[...,1]>H-m);w=np.clip((cf-.05)/.5,0,1)*(1-LOW)+LOW;w[out]*=.15
    # a joint that jumps away for a frame or two and comes back was a misread
    p=np.pad(px,[(MED,MED),(0,0),(0,0)],mode='edge');med=np.median(np.stack([p[i:i+T] for i in range(2*MED+1)]),0);w=w*np.where(np.linalg.norm(px-med,axis=2)>JUMP*size,.08,1)
    par={13:11,14:12,15:13,16:14,25:23,26:24,27:25,28:26,17:15,19:15,21:15,18:16,20:16,22:16,29:27,31:27,30:28,32:28};nx,nw=px.copy(),wo.copy();c2=(px[:,TR]).mean(1);cw=wo[:,TR].mean(1)
    def run(x,ww,lo,hi,need,nf=1.):
        n_=max(3,int(SPAN*fps/30)|1);k=np.ones(n_)/n_;q=np.pad(x,[(n_//2,n_//2),(0,0)],mode='edge');q=np.stack([np.convolve(y,k,'valid') for y in q.T],1);sp=np.linalg.norm(np.gradient(q,axis=0),axis=1)*fps;r=max(1,int(.08*fps))
        if nf<1:   # a strike travels one way for several frames; flicker goes back and forth and gets nowhere
            h=max(2,int(round(.07*fps)));p_=np.pad(x,[(h,h),(0,0)],mode='edge');net=np.linalg.norm(p_[2*h:]-p_[:-2*h],axis=1);way=np.array([np.linalg.norm(np.diff(p_[i:i+2*h+1],axis=0),axis=1).sum() for i in range(T)]);sp=np.maximum((sp-.25)/.9,(net/(2*h)*fps-FT[0])/FT[1]*np.clip((net/(way+1e-6)-CO[0])/CO[1],0,1))*.9+.25;e=np.pad(ww,h+1,mode='edge');firm=np.clip((np.array([e[i:i+2*h+3].min() for i in range(T)])-.75)/.2,0,1);lo=lo/AR*(1-firm)+lo*firm;nf=nf*firm+1-firm   # only where the arm was clearly seen all the way
        e=np.pad(sp,r,mode='edge');sp=np.array([e[i:i+2*r+1].max() for i in range(T)]);f=np.clip((sp-.25)/.9,0,1)  # body heights a second
        return local(x,ww,fps,HI*hi*(1-f)+LO*lo*f,need*NEED*(1-f*(1-nf)))
    base=run(c2/size,w[:,TR].mean(1),.2,.4,1.2)*size
    for j in HEAD+TR:
        nx[:,j]=base+run((px[:,j]-c2)/size,w[:,j],.24,.5,1.4)*size;nw[:,j]=run(wo[:,j]-cw,w[:,j],.3,.6,1.8)
    for j in(13,14,25,26,15,16,27,28,17,19,21,18,20,22,29,31,30,32):
        q=par[j];s=np.minimum(w[:,j],w[:,q]);z=np.concatenate([(px[:,j]-px[:,q])/size,wo[:,j]-wo[:,q]],1)
        g=AR if j in(13,14,15,16) else 1.;a=run(z[:,:2],s,.2*g,.5,1.2,NF if g<1 else 1.);b=run(z[:,2:],s,.26*ZL*g,.55*ZL,1.5,NF if g<1 else 1.);nx[:,j]=nx[:,q]+a*size;nw[:,j]=nw[:,q]+b
    state=np.where(out,2,np.where(cf<.35,1,0));return nx,nw,state   # 0 seen, 1 hidden and estimated, 2 outside the picture

def face(wo,cf,fps):
    """Which way the head points, from ears, eyes and nose together. Returns left and forward directions, steadied; a glance that no neighbour supports is ignored."""
    T=len(wo);x=u(u(wo[:,7]-wo[:,8])+u(wo[:,3]-wo[:,6]));f=wo[:,0]-(wo[:,7]+wo[:,8])/2;f=u(f-(f*x).sum(1,keepdims=True)*x);c=cf[:,[0,2,5,7,8]].mean(1);w=np.clip((c-.1)/.6,.02,1)
    r=max(2,int(.25*fps))
    for v in(x,f):
        p=np.pad(v,[(r,r),(0,0)],mode='edge');pw=np.pad(w,r,mode='edge');m=u(np.array([(p[i:i+2*r+1]*pw[i:i+2*r+1,None]).sum(0) for i in range(T)]));w=w*np.clip(((v*m).sum(1)-.35)/.4,.01,1)
    b=np.full(T,.4);x=u(local(x,w,fps,b,2.5,1.5));f=local(f,w,fps,b,2.5,1.5);f=u(f-(f*x).sum(1,keepdims=True)*x);return x,f

def adopt(people,fps):
    """Two names on one body, or one name lost and the other slowly slid onto the lost one's body: it belongs to whoever stood there when the two were last clearly apart."""
    if len(people)!=2:return 0
    TR=(11,12,23,24);trunk=lambda q:np.array([q['px'][j][:2] for j in TR],float);siz=lambda x:np.linalg.norm(x[0]+x[1]-x[2]-x[3])/2;n=min(len(p['looks']) for p in people);ref=None;moved=0
    def give(a,b,t,add):   # everything b saw goes to a
        for k in('looks','outline','hands'):
            A,B=people[a].get(k),people[b].get(k)
            if isinstance(A,list) and isinstance(B,list) and t<len(A) and t<len(B):
                if k=='looks':A[t],B[t]=(list(A[t])+list(B[t]) if add else B[t]),[]
                else:A[t],B[t]=(A[t] or B[t]),None
    for t in range(n):
        L=[p['looks'][t] for p in people];M=[np.median([trunk(q) for q in l],0) if l else None for l in L]
        if M[0] is not None and M[1] is not None:
            s=max(siz(M[0]),siz(M[1]),1.);far=np.linalg.norm(M[0].mean(0)-M[1].mean(0))
            if far>.9*s and min(siz(M[0]),siz(M[1]))>.6*s:ref=(t,M[0].mean(0),M[1].mean(0),s);continue
            one=np.linalg.norm(M[0]-M[1],axis=1).max()<.33*s
        else:one=False
        if ref is None or t-ref[0]>1.2*fps or np.linalg.norm(ref[1]-ref[2])<.9*ref[3]:continue
        for b in(0,1):
            a=1-b
            if M[b] is None or (M[a] is not None and not one):continue
            c=M[b].mean(0);da,db=np.linalg.norm(c-ref[1+a]),np.linalg.norm(c-ref[1+b])
            if da<.5*db and db>.8*ref[3]:give(a,b,t,one);moved+=1;break
    return moved

RATIO=7.
def unsquash(looks,fps,W,H):
    """In a close-up the tracker squeezes the whole body into the picture: hips on the chest, knees at the belt. The face is right even then, and a trunk is about seven times as long as eyes to mouth.
    Hips and legs go back to where they belong, mostly below the edge of the picture. Only when the feet are out of the picture."""
    N=np.linalg.norm;T=len(looks);f=np.full(T,np.nan);tr=np.full(T,np.nan);feet=np.zeros(T,bool);ok=np.zeros(T,bool)
    for t,L in enumerate(looks):
        if not L:continue
        P=np.median([np.array(q['px'],float) for q in L],0);f[t]=N(P[[2,5],:2].mean(0)-P[[9,10],:2].mean(0));tr[t]=N(P[[11,12],:2].mean(0)-P[[23,24],:2].mean(0));ok[t]=P[[0,2,5,9,10],2].min()>.7 and P[[11,12],2].min()>.5;feet[t]=max(P[27,2]*(P[27,1]<.97*H),P[28,2]*(P[28,1]<.97*H))>.5
    g=ok&feet&(f>4);r0=float(np.clip(np.median(tr[g]/f[g]),6,8.5)) if g.sum()>10 else RATIO;s=ok&~feet
    if s.sum()<3:return np.zeros(T)
    k=np.where(s,r0*f/np.maximum(tr,1),1.);k=np.where(np.isfinite(k),k,1.);i=np.where(ok&np.isfinite(f))[0]
    if len(i)<3:return np.zeros(T)
    k=np.interp(np.arange(T),i,k[i]);n=max(1,int(.1*fps));k=np.array([np.median(k[max(0,t-n):t+n+1]) for t in range(T)]);k=np.convolve(np.pad(k,n,mode='edge'),np.ones(2*n+1)/(2*n+1),'valid');done=np.zeros(T)
    for t,L in enumerate(looks):
        a=float(np.clip(k[t],1,3.2));a=1+(a-1)*min(1,max(0,(a-1.08)/.12))
        if a<1.02 or feet[t]:continue
        done[t]=min(1,(a-1)/.35)
        for q in L:
            P=np.array(q['px'],float);S=P[[11,12],:2].mean(0);h=P[[23,24],:2].mean(0);n_=S+(h-S)*a+(P[23:33,:2]-h)*a;P[23:33,:2]=n_;out=(n_[:,0]<0)|(n_[:,0]>W)|(n_[:,1]<0)|(n_[:,1]>H);P[23:33,2]*=np.where(out,.05,.75);q['px']=P.round(2).tolist()
            # squeezed in the picture meant tipped towards the camera in space: a trunk seen at full length stands up. Head and arms keep the way they point
            w=np.array(q['world'],float);v=(w[11]+w[12]-w[23]-w[24])/2;l=N(v);n_=v*np.array([1,1,1-done[t]]);w[:23]+=n_/(N(n_)+1e-9)*max(l,.46*done[t])-v;q['world']=w.round(4).tolist()
    return done

LEAN_=.075;WIN=2;LONG=.43;GUARD=.68   # an arm held in guard reaches this much of its length: less is never a strike
def taken(people,fps):
    """An arm that lies along the other one's leg, elbow and wrist both, is that leg: a kick that lands was read as a punch thrown by whoever is hit. So is an arm longer than an arm can be. Those readings count as not seen."""
    N=np.linalg.norm;T=min(len(p['looks']) for p in people);hit=0;own=[]
    med=lambda L:np.median([np.array(q['px'],float) for q in L],0) if L else None;tr=lambda P:N(P[[11,12],:2].mean(0)-P[[23,24],:2].mean(0))
    M=[[med(p['looks'][t]) for t in range(T)] for p in people]
    for m in M:
        x=np.array([tr(P) if P is not None else np.nan for P in m])/.3;own.append([np.nanmax([x[t],np.nanmedian(x[max(0,t-fps):t+fps+1])]) if P is not None else 1. for t,P in enumerate(m)] if np.isfinite(x).any() else [1.]*T)
    def seg(p,a,b):
        d=b-a;return N(p-a-d*np.clip((p-a)@d/(d@d+1e-6),0,1))
    for k,p in enumerate(people):
        for t in range(T):
            # her leg as anybody saw it now or a few frames away: in the very frames where it is taken for an arm, it is missing on its owner
            LG=[]
            for j,o in enumerate(people):
                if j==k:continue
                for v in range(max(0,t-WIN),min(T,t+WIN+1)):
                    for q in o['looks'][v] or []:
                        O=np.array(q['px'],float)
                        for h in(0,1):
                            if min(O[25+h,2],O[27+h,2])>=.5 and min(O[27+h,1],O[25+h,1])<O[23+h,1]+.12*own[k][t]:LG.append((O[[23+h,25+h,27+h,31+h],:2]))
            for q in p['looks'][t] or []:
                P=np.array(q['px'],float);z=own[k][t];ch=False
                for i in(0,1):
                    sh,e,w=P[11+i,:2],P[13+i,:2],P[15+i,:2];bad=N(w-e)+N(e-sh)>LONG*z*1.15 and N(w-sh)>LONG*z
                    if not bad and LG:
                        for O in LG:   # the leg is up where the arm is; elbow and wrist both on it
                            on=lambda v:min(seg(v,O[0],O[1]),seg(v,O[1],O[2]),seg(v,O[2],O[3]))
                            if max(on(w),on(e))<LEAN_*z:bad=True;break
                    if bad:J=[13+i,15+i,17+i,19+i,21+i];P[J,2]=np.minimum(P[J,2],.04);ch=True;hit+=1
                if ch:q['px']=P.round(3).tolist()
    return hit
def honest(w,st,cf,fps,slack=.05,raw=None,size=1.):
    """An arm nobody can see does not strike. While it is out of sight its reach stays between what it was when last seen and when seen again; if it would shoot out further, it glides from the one pose to the other."""
    N=np.linalg.norm;T=len(w);out=w.copy();F=[];BLIP=max(2,round(.133*fps))
    for t in range(T):
        x=u(w[t,11]-w[t,12]);y=(w[t,11]+w[t,12]-w[t,23]-w[t,24]);y=u(y-(y@x)*x);F.append(np.stack([x,y,np.cross(x,y)]))
    F=np.array(F);done=np.zeros((T,2))
    for i in(0,1):
        H=[13+i,15+i,17+i,19+i,21+i];sh=w[:,11+i];r=N(w[:,15+i]-sh,axis=1);full=N(w[:,13+i]-sh,axis=1)+N(w[:,15+i]-w[:,13+i],axis=1);r=r/np.maximum(full,1e-6)
        no=(np.maximum(st[:,13+i],st[:,15+i])>0)|(np.minimum(cf[:,13+i],cf[:,15+i])<.35)
        if raw is not None:   # half sure, and somewhere else every frame: that is guessing, not seeing
            q=(raw[:,15+i,:2]-raw[:,11+i,:2])/size;j=np.r_[0,N(q[1:]-q[:-1],axis=1)];roll=lambda x:np.array([x[max(0,t-2):t+3].mean() for t in range(T)]);no|=(roll(j)>.12)&(roll(np.minimum(cf[:,13+i],cf[:,15+i]))<.5)
            for t in range(T):   # away and back within a tenth of a second or so: no hand does that, the reading was on something else
                for a in range(max(0,t-BLIP+1),t):
                    b=min(T-1,a+BLIP)
                    if any(N(q[a]-q[c])<.1 and min(N(q[t]-q[a]),N(q[t]-q[c]))>.2 for c in range(t+1,b+1)):no[t]=True;break
        loc=np.einsum('tab,tjb->tja',F,w[:,H]-sh[:,None]);d=np.diff(np.r_[0,no.astype(int),0])
        for a,b in zip(np.where(d==1)[0],np.where(d==-1)[0]):
            A,B=a-1 if a>0 else None,b if b<T else None
            if A is None and B is None:continue
            A=B if A is None else A;B=A if B is None else B;k=(np.arange(a,b)-a+1)/(b-a+1);top=np.maximum(r[A]*(1-k)+r[B]*k+slack,GUARD);over=np.clip((r[a:b]-top)/.08,0,1)
            if over.max()<=0:continue
            n=max(1,int(.07*fps));e=np.pad(over,n,mode='edge');over=np.array([e[j:j+2*n+1].max() for j in range(b-a)]);over=np.convolve(np.pad(over,n),np.ones(2*n+1)/(2*n+1),'valid')*(1.) if b-a>2*n else over
            for j,t in enumerate(range(a,b)):
                g=[]
                for c in range(len(H)):
                    p,q=loc[A,c]-(loc[A,0] if c else 0),loc[B,c]-(loc[B,0] if c else 0);g.append(u(p*(1-k[j])+q*k[j])*(N(p)*(1-k[j])+N(q)*k[j]))
                g=np.array(g);g[1:]+=g[0];m=loc[t]*(1-over[j])+g*over[j];L0,L1=N(loc[t,0]),N(loc[t,1]-loc[t,0]);m0=u(m[0])*L0;m[1:]=m0+(m[1:]-m[0])*(L1/max(N(m[1]-m[0]),1e-6));m[0]=m0
                out[t,H]=sh[t]+m@F[t];done[t,i]=over[j]
    return out,done
