"""One connected skeleton. Every bone hangs from its parent and keeps its length. Bones that were seen follow the picture; bones that were
not seen (hidden, or outside the frame) keep the last joint angle that was, move with the body they hang from, and ease back when the limb returns."""
import numpy as np
u=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
BONES=((23,25),(24,26),(25,27),(26,28),(27,29),(27,31),(28,30),(28,32),(11,13),(12,14),(13,15),(14,16),(15,17),(15,19),(15,21),(16,18),(16,20),(16,22))
PAIR={23:24,24:23,25:26,26:25,27:28,28:27,29:30,30:29,31:32,32:31,11:12,12:11,13:14,14:13,15:16,16:15,17:18,18:17,19:20,20:19,21:22,22:21}
MERGE=.06
DBG=None
ARMON=(.22,.12)
PARENT={25:23,26:24,13:11,14:12}
ON=(.36,.2)   # how sure the tracker must be before a joint counts as seen, and when it stops counting
def runs(m):
    d=np.diff(np.r_[0,m.astype(int),0]);return list(zip(np.where(d==1)[0],np.where(d==-1)[0]))
def soft(x,n):
    n=max(3,int(n)|1);g=np.hanning(n+2)[1:-1];g/=g.sum();p=np.pad(x,[(n//2,n//2)]+[(0,0)]*(x.ndim-1),mode='edge');return np.apply_along_axis(lambda c:np.convolve(c,g,'valid'),0,p)
def turn(a,b,k):
    """Direction a turned a fraction k of the way to b, along the shortest arc."""
    c=np.clip(a@b,-1,1);w=np.arccos(c)
    if w<1e-4:return b
    if w>3.1:x=np.cross(a,[.3,.1,1.]);b=u(b+.05*u(x));c=np.clip(a@b,-1,1);w=np.arccos(c)
    return u((np.sin((1-k)*w)*a+np.sin(k*w)*b)/np.sin(w))
def sure(cf,out,px,size,fps,keep,nw):
    """Which joints were really seen. Switches on and off slowly, so a doubtful joint does not flicker between seen and guessed."""
    T=len(cf);c=soft(cf*~out,.24*fps);ok=np.zeros(cf.shape,bool)
    for j in range(33):
        on=False;K=ARMON if 13<=j<23 else ON
        for t in range(T):
            on=c[t,j]>(K[1] if on else K[0]) and not out[t,j];ok[t,j]=on
        for a,b in runs(ok[:,j]):   # reach back to where it became believable
            while a>0 and c[a-1,j]>K[1]+.03 and not out[a-1,j]:a-=1;ok[a,j]=True
    # two legs (or arms) lying exactly on each other are one limb read twice, unless both are clearly seen: the less certain one is not believed
    twin=np.zeros((T,33),bool)
    for a,b,c_,d in((25,26,27,28),(13,14,15,16)):
        n=(np.linalg.norm(px[:,a]-px[:,b],axis=1)<MERGE*size)&(np.linalg.norm(px[:,c_]-px[:,d],axis=1)<MERGE*size)
        for s,e in runs(n):
            l=cf[s:e][:,[a,c_]].min(1).mean();q=cf[s:e][:,[b,d]].min(1).mean()
            if min(l,q)<.72:
                for j in((a,c_) if l<q else (b,d)):twin[s:e,j]=True
    # a raised leg that seems to drop straight down and jump back up while it was hardly seen never dropped: that is the tracker's default guess
    v=u(nw[:,[25,26]]-nw[:,[23,24]]);ang=np.degrees(np.arccos(np.clip(v[...,1],-1,1)))
    for i,(k,a_,h,to) in enumerate(((25,27,29,31),(26,28,30,32))):
        ang_=ang;ang=ang_[:,i];firm=soft(cf[:,k],.1*fps)>.5
        for a,b in runs(~firm):
            if a<2 or b>T-2 or b-a>.7*fps:continue
            hi=min(ang[max(0,a-3):a].max(),ang[b:b+3].max())
            if DBG is not None:DBG.append((k,int(a),int(b),int(hi),int(ang[a:b,].min())))
            if hi>55 and ang[a:b].min()<.55*hi:
                q=np.where(ang[a:b]<.8*hi)[0];lo_,up_=max(1,a+q[0]-1),min(T-1,a+q[-1]+2)
                for j in(k,a_,h,to):ok[lo_:up_,j]=False
        ang=ang_
    ok&=~twin;keep=keep if keep is not None else np.zeros((T,33),bool);ok|=keep
    least=max(3,int(.15*fps))
    for j in range(11,33):
        for a,b in runs(~ok[:,j]):
            if b-a<=2 and a>0 and b<T and not out[a:b,j].any():ok[a:b,j]=True
        for a,b in runs(ok[:,j]):
            if b-a<least and not keep[a:b,j].any():ok[a:b,j]=False
    for p,c1 in((25,27),(26,28),(27,29),(27,31),(28,30),(28,32),(13,15),(14,16),(15,17),(15,19),(15,21),(16,18),(16,20),(16,22)):
        if c1>28 or 16<c1<23:ok[:,c1]&=ok[:,p]   # a foot or hand is only seen when its ankle or wrist is
    return ok,twin
def ang(a,b):return np.degrees(np.arccos(np.clip((a*b).sum(-1),-1,1)))
def believe(loc,good,c,fps):
    """Readings no limb could make, taken out before the gaps are filled. A bone that swings away and is back within a tenth of a second did not move;
    and the last or first moments before a limb goes out of sight often belong to something else."""
    good=good.copy();T=len(good);most=max(1,int(round(.1*fps)))
    for n in range(1,most+1):
        for t in range(1,T-n):
            if not(good[t-1] and good[t+n] and good[t:t+n].all()):continue
            back=ang(loc[t-1],loc[t+n]);out=ang(loc[t:t+n],loc[t-1]).min();o2=ang(loc[t:t+n],loc[t+n]).min()
            if min(out,o2)>22 and back<.45*min(out,o2):good[t:t+n]=False
    for a,b in runs(good):
        for side in(0,1):
            if (a==0 and side==0) or (b==T and side==1) or b-a<6:continue
            I=range(a,b) if side==0 else range(b-1,a-1,-1);I=list(I)[:min(most+1,(b-a)//2)+3];cut=0
            for k in range(min(most+1,(b-a)//2)):
                q=I[k+1:k+3]
                if len(q)<2:break
                step=ang(loc[I[k]],loc[q[0]]);nx=ang(loc[q[0]],loc[q[1]])
                if step>16 and step>2.2*nx+6 and c[I[k]]<.97:cut=k+1
            for k in range(cut):good[I[k]]=False
    return good
def frames(nw,fps,legs):
    """The body the limb hangs from: turns with the hips (or shoulders). Legs of someone standing keep to the vertical; someone falling takes them along."""
    up=u((nw[:,11]+nw[:,12]-nw[:,23]-nw[:,24])/2)
    if legs:
        tilt=np.degrees(np.arccos(np.clip(-up[:,1],-1,1)));k=soft(np.clip((tilt-35)/25,0,1),.2*fps)[:,None];up=u(k*up+(1-k)*np.array([0,-1.,0]));x=(nw[:,23]-nw[:,24])*.7+(nw[:,11]-nw[:,12])*.3
    else:x=nw[:,11]-nw[:,12]
    up=u(soft(up,.2*fps));x=soft(x,.3*fps);x=u(x-(x*up).sum(1,keepdims=True)*up);return np.stack([x,up,np.cross(x,up)],1)   # rows
def connect(px,nw,cf,size,W,H,fps,raw=None,keep=None):
    """px, nw: steadied picture and 3D points. Returns the same points as one connected rig, the state of every joint, and which were doubled."""
    T=len(px);m=.008*W;R=px if raw is None else raw;off=lambda p:(p[...,0]<m)|(p[...,0]>W-m)|(p[...,1]<m)|(p[...,1]>H-m);out=off(R)|off(px);ok,twin=sure(cf,out,px,size,fps,keep,nw)
    # on the floor and partly out of the picture the trunk is mostly a guess too: a body at rest turns slowly
    TR_=[11,12,23,24];up=u((nw[:,11]+nw[:,12]-nw[:,23]-nw[:,24])/2);tl=np.degrees(np.arccos(np.clip(-up[:,1],-1,1)));gone=off(R)[:,TR_].mean(1)+(cf[:,TR_].mean(1)<.45);w_=soft(np.clip((tl-48)/14,0,1)*np.clip(.55+gone,0,1),.3*fps)
    if (w_>.05).any():
        nw=nw.copy();c=nw[:,[23,24]].mean(1,keepdims=True);rel=nw-c;calm=soft(soft(rel,.8*fps),.4*fps);k=np.minimum(1,w_*1.25)[:,None,None];m_=rel*(1-k)+calm*k
        for A_,B_ in((11,12),(23,24)):   # keep the width of shoulders and hips
            mid_=(m_[:,A_]+m_[:,B_])/2;d_=u(m_[:,A_]-m_[:,B_])*np.linalg.norm(rel[:,A_]-rel[:,B_],axis=1,keepdims=True)/2;m_[:,A_],m_[:,B_]=mid_+d_,mid_-d_
        h_=(m_[:,11]+m_[:,12])/2;L_=np.median(np.linalg.norm((rel[:,11]+rel[:,12])/2,axis=1));g_=u(h_)*(np.linalg.norm(h_,axis=1,keepdims=True)*(1-k[:,0])+L_*k[:,0])-h_;m_[:,:23]+=g_[:,None];nw[:]=c+m_
    P,Q=px.copy(),nw.copy();LG,AR=frames(nw,fps,True),frames(nw,fps,False);D={};see={}
    # bone lengths: one number for left and right together, from the moments it was seen
    LN={}
    for p,c in BONES:
        v=[]
        for a,b in((p,c),(PAIR[p],PAIR[c])):
            g=ok[:,a]&ok[:,b];l=np.linalg.norm(nw[:,b]-nw[:,a],axis=1);v+=list(l[g])
        LN[p,c]=np.median(v) if len(v)>5 else np.median(np.linalg.norm(nw[:,c]-nw[:,p],axis=1))
    # picture size of a metre, over time, from bones seen side-on
    s=np.full(T,np.nan)
    for t in range(T):
        r=[np.linalg.norm(px[t,c]-px[t,p])/np.linalg.norm((nw[t,c]-nw[t,p])[:2]) for p,c in BONES[:4]+BONES[8:12] if ok[t,p] and ok[t,c] and np.linalg.norm((nw[t,c]-nw[t,p])[:2])>.6*LN[p,c]]
        if r:s[t]=np.median(r)
    k=np.median(np.linalg.norm((nw[:,11]+nw[:,12]-nw[:,23]-nw[:,24])/2,axis=1));g=~np.isnan(s);s=np.interp(np.arange(T),np.where(g)[0],s[g]) if g.sum()>3 else np.full(T,size/3.4/max(k,.2));s=soft(s,1.*fps)
    ease=max(3,int(.3*fps));short=int(.6*fps)
    faint=soft(cf*~off(R)*~twin,.5*fps);tilt=np.degrees(np.arccos(np.clip(-u((nw[:,11]+nw[:,12]-nw[:,23]-nw[:,24])/2)[:,1],-1,1)));down=soft(np.clip((tilt-55)/15,0,1),.2*fps)
    for p,c in BONES:
        F=LG if p in(23,24,25,26,27,28) else AR;d=u(nw[:,c]-nw[:,p]);loc=np.einsum('tij,tj->ti',F,d)
        good=ok[:,c]&(ok[:,p]|(p in(11,12,23,24)));good=believe(loc,good,cf[:,c],fps);new=loc.copy();lead=max(2,int(round(.14*fps)))
        if not good.any():   # never seen in this clip: one resting angle, no made-up motion
            w=cf[:,c]+.02;new[:]=u((loc*w[:,None]).sum(0)[None])[0]
        else:
            for a,b in runs(~good):
                def last(ix):   # the last angle it was really sure of, not the blur while it was slipping away
                    w=cf[ix,c]**2*np.exp(-np.arange(len(ix))/(.1*fps))+1e-6;return u((loc[ix]*w[:,None]).sum(0))
                A=last(np.arange(a-1,max(-1,a-1-int(.2*fps)),-1)) if a>0 else None;B=last(np.arange(b,min(T,b+int(.2*fps)))) if b<T else None;n=b-a
                if A is None:A=B
                if B is None:B=A
                stops=[(a-1,A)]
                if n>short:   # half-seen for a while and always saying the same: one calm waypoint, never a movement
                    for i,k_ in runs(faint[a:b,c]>.2):
                        i+=a;k_+=a;w=faint[i:k_,c];q=(loc[i:k_]*w[:,None]).sum(0)/w.sum()
                        if k_-i>=.25*fps and np.linalg.norm(q)>.93:stops.append(((i+k_)//2,u(q)))
                stops.append((b,B))
                for (t0,x0),(t1,x1) in zip(stops,stops[1:]):
                    for t in range(max(a,t0),min(b,t1+1)):
                        x=(t-t0)/(t1-t0) if t1-t0<=short else np.clip(1-(t1-t)/(ease+1),0,1);new[t]=turn(x0,x1,x*x*(3-2*x))
                # leave from where it really was and arrive where it really is, instead of jumping to the average
                for t in range(a,b):
                    if a>0 and t-a<lead:x=(t-a+1)/(lead+1);new[t]=turn(loc[a-1],new[t],x*x*(3-2*x))
                    if b<T and b-1-t<lead:x=(b-t)/(lead+1);new[t]=turn(loc[b],new[t],x*x*(3-2*x))
        v=np.einsum('tji,tj->ti',F,new)
        if (down>.01).any():   # on the ground: an arm or leg nobody sees rests, it is not held up in the air
            k_=down*~good;q=PARENT.get(p)
            if q is not None:   # a bent knee may point up, but the foot comes back down to the floor
                need=np.clip(-D[q,p][:,1]*LN[q,p]/LN[p,c],-.95,.95);y=np.minimum(np.maximum(v[:,1],need),np.minimum(need+.2,.95));flat=u(v*[1,0,1])*np.sqrt(np.maximum(1-y*y,0))[:,None];flat[:,1]=y;v=u(v*(1-k_[:,None])+flat*k_[:,None])
            else:y=np.clip(v[:,1],-.75,.2);flat=u(v*[1,0,1])*np.sqrt(np.maximum(1-y*y,0))[:,None];flat[:,1]=y;v=u(v*(1-k_[:,None])+flat*k_[:,None])
            for t in range(1,T):   # a body at rest does not turn its hidden limbs: hold them where they are in the room
                if down[t]>.6 and not good[t]:
                    n_=np.where(good[t:t+ease+1])[0];x=0 if not len(n_) else 1-n_[0]/(ease+1);v[t]=turn(v[t-1],v[t],x)
        D[p,c]=v;see[p,c]=good
    for p,c in BONES:
        g=see[p,c]
        Q[:,c]=Q[:,p]+D[p,c]*LN[p,c]
        moved=np.linalg.norm(P[:,p]-px[:,p],axis=1)>1e-6
        est=P[:,p]+D[p,c][:,:2]*(LN[p,c]*s)[:,None];P[:,c]=np.where((g&~moved)[:,None],px[:,c],est)
    st=np.where(ok,0,1)
    for p,c in BONES:st[~see[p,c],c]=np.maximum(st[~see[p,c],c],1)
    st=np.where((st>0)&off(P),2,st);st[:,[11,12,23,24]]=np.where(out[:,[11,12,23,24]],2,np.where(cf[:,[11,12,23,24]]<.35,1,0));st[:,:11]=np.where(out[:,:11],2,np.where(cf[:,:11]<.35,1,0))
    return P,Q,st,twin

def head(x,f,rawx,rawf,nw,st,fps,wild=38):
    """The head is part of the same rig. When the face is outside the picture, or its readings jump about, it keeps its last sure angle on the shoulders; and it never turns faster than a head can."""
    T=len(x);F=frames(nw,fps,False)
    up=u((nw[:,11]+nw[:,12]-nw[:,23]-nw[:,24])/2);lie=soft((np.degrees(np.arccos(np.clip(-up[:,1],-1,1)))>55).astype(float),.2*fps)   # lying down, half out of the picture: the head rests with the shoulders
    off_=lambda a,b:np.degrees(np.arccos(np.clip((a*b).sum(1),-1,1)))
    bad=(soft(np.maximum(off_(rawx,x),off_(rawf,f)),.35*fps)>wild)|(lie>.35)|(st[:,[0,7,8]]==2).all(1)
    for a,b in runs(~bad):
        if b-a<.2*fps:bad[a:b]=True
    for a,b in runs(bad):
        if b-a<3:bad[a:b]=False
    ease=max(3,int(.3*fps));short=int(.6*fps);out=[]
    if bad.all():return x,f,bad
    for v in(x,f):
        l=np.einsum('tij,tj->ti',F,v);n=l.copy()
        for a,b in runs(bad):
            A=l[a-1] if a>0 else l[b];B=l[b] if b<T else A
            for t in range(a,b):
                k=(t-a+1)/(b-a+1) if b-a<=short else np.clip(1-(b-t)/(ease+1),0,1);n[t]=turn(A,B,k*k*(3-2*k))
        w=np.einsum('tji,tj->ti',F,n)
        most=np.radians(430/fps)
        for order in(range(1,T),range(T-2,-1,-1)):
            for t in order:
                p=w[t-1] if order.step==1 else w[t+1];g=np.arccos(np.clip(p@w[t],-1,1))
                if g>most:w[t]=turn(w[t],p,1-most/g)
        out.append(w)
    x=u(out[0]);f=out[1];return x,u(f-(f*x).sum(1,keepdims=True)*x),bad
