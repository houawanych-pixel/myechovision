"""Makes the tracked joints match the picture. The tracker's flat joint positions are far better than its depth guess, so each
limb takes its direction in the picture from the picture and only its depth from the 3D guess. Looks both ways in time, so nothing lags."""
import numpy as np
LIMB=[(11,13),(13,15),(12,14),(14,16),(23,25),(25,27),(24,26),(26,28)]
PAIR=[(0,2),(1,3),(4,6),(5,7)]
CARRY={13:[],15:[17,19,21],14:[],16:[18,20,22],25:[],27:[29,31],26:[],28:[30,32]}
def savgol(n):
    """Weights of a smoothing window that keeps the height of a peak (fits a parabola)."""
    h=n//2;x=np.arange(-h,h+1);A=np.vander(x,3,increasing=True);w=np.hanning(n+2)[1:-1];return np.linalg.solve((A*w[:,None]).T@A,(A*w[:,None]).T)[0]
def slide(x,k):
    h=len(k)//2;p=np.pad(x,[(h,h)]+[(0,0)]*(x.ndim-1),mode='edge');return sum(k[i]*p[i:i+len(x)] for i in range(len(k)))
def bell(x,n):
    n|=1;k=np.hanning(n+2)[1:-1];return slide(x,k/k.sum())
def despike(X,size,tol):
    """A joint that jumps away for a frame or two and comes back was a misread."""
    p=np.pad(X,[(3,3),(0,0),(0,0)],mode='edge');m=np.median(np.stack([p[i:i+len(X)] for i in range(7)]),0)
    return np.linalg.norm(X-m,axis=2)/size[:,None]>tol
def fill(X,bad):
    t=np.arange(len(X));X=X.copy()
    for j in range(X.shape[1]):
        b=bad[:,j]
        if b.any() and (~b).sum()>3:
            for c in range(X.shape[2]):X[b,j,c]=np.interp(t[b],t[~b],X[~b,j,c])
    return X
def refine(wo,px,vis,fps,use=1.,win=.27,tol=.16,zwin=.4):
    """wo: T,33,3 metres, y down. px: T,33,2 pixels. vis: T,33. No gaps. Returns both, cleaned."""
    mid=lambda q,a,b:(q[:,a]+q[:,b])/2;tor=np.linalg.norm(mid(px,11,12)-mid(px,23,24),axis=1);sz=np.maximum(bell(tor,int(fps)),np.median(tor)*.4)*3.4
    if tol:
        bad=despike(px,sz,tol);px=fill(px,bad);wo=fill(wo,bad)
    odd=lambda s:max(3,int(round(fps*s))//2*2+1)
    if win:px=slide(px,savgol(odd(win)));wo=slide(wo,savgol(odd(zwin)))
    if not use:return wo,px
    D3=np.stack([wo[:,b]-wo[:,a] for a,b in LIMB],1);D2=np.stack([px[:,b]-px[:,a] for a,b in LIMB],1);V=np.stack([np.minimum(vis[:,a],vis[:,b]) for a,b in LIMB],1)
    Lw=np.median(np.linalg.norm(D3,axis=2),0)
    for a,b in PAIR:Lw[[a,b]]=Lw[[a,b]].mean()
    # pixels per metre, from all limbs that lie across the picture
    n3=np.linalg.norm(D3[...,:2],axis=2);n2=np.linalg.norm(D2,axis=2);s=(n2*n3*V).sum(1)/((n3**2*V).sum(1)+1e-6);s=bell(s,int(fps*1.2))
    s=np.maximum(s,1e-6)
    # a limb can never look longer than it is
    r=n2/(Lw*s[:,None]);top=np.percentile(r,97,axis=0);k=np.clip(np.median(top),.8,1.35);s=s*k
    out=wo.copy();new=np.zeros_like(D3)
    for i in range(len(LIMB)):
        f=D2[:,i]/s[:,None]/Lw[i];m=np.linalg.norm(f,axis=1);f=f/np.maximum(m,1)[:,None];m=np.minimum(m,1)
        u=D3[:,i]/(np.linalg.norm(D3[:,i],axis=1,keepdims=True)+1e-9);zp=np.sqrt(np.maximum(1-m*m,0));zg=np.abs(u[:,2])
        z=np.where(u[:,2]<0,-1,1)*(ZP*zp+(1-ZP)*zg)
        # where the picture says nothing about depth sign, let the guess fade through zero
        z=np.where(zg<.15,u[:,2]/.15*np.abs(z),z)
        d2=f/np.maximum(m,1e-6)[:,None];h=np.sqrt(np.maximum(1-np.clip(z,-1,1)**2,0));q=np.concatenate([d2*h[:,None],z[:,None]],1)
        w=(use*np.clip((m-.12)/.2,0,1)*np.clip((V[:,i]-.25)/.35,0,1))[:,None]
        q=q*w+u*(1-w);q/=np.linalg.norm(q,axis=1,keepdims=True)+1e-9;new[:,i]=q*Lw[i]
    for i,(a,b) in enumerate(LIMB):
        old=out[:,b].copy();out[:,b]=out[:,a]+new[:,i]
        for c in CARRY[b]:out[:,c]+=out[:,b]-old
    return out,px
ZP=0.   # trust the picture for direction, the 3D guess for how much of the limb points at the camera
