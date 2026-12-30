"""The film's own camera, frame by frame. Spots on the floor and in the room behind are followed from picture to picture; from how they shift, the turn, the travel, the zoom and the
roll of the camera come out. With that every foot has one true place on one floor that stands still, however much the camera swings."""
import numpy as np
from rigid import soft
def level(p,cam,D=None):
    """Picture points to places: x right, y up, z ahead, camera level at the origin on height h. Points on the floor unless D gives how far ahead they are."""
    u=(p[...,0]-cam['cx'])/cam['f'];v=(p[...,1]-cam['cy'])/cam['f'];c,s=np.cos(cam['tilt']),np.sin(cam['tilt']);dn=v*c+s;ah=c-v*s;k=cam['h']/np.maximum(dn,1e-3) if D is None else D/np.maximum(ah,.05);return np.stack([u*k,cam['h']-dn*k,ah*k],-1)
def flat(X,cam):
    c,s=np.cos(cam['tilt']),np.sin(cam['tilt']);d=cam['h']-X[...,1];y=d*c-X[...,2]*s;z=np.maximum(d*s+X[...,2]*c,.05);return np.stack([cam['f']*X[...,0]/z+cam['cx'],cam['f']*y/z+cam['cy']],-1)
def spin(X,a):
    """Level camera places turned by a: a camera that looks a to the right, seen in the room."""
    c,s=np.cos(a),np.sin(a);return np.stack([X[...,0]*c+X[...,2]*s,X[...,1],-X[...,0]*s+X[...,2]*c],-1)
def bend(q,sim,cam):   # calm picture -> film
    r,z,up=[sim[...,i] for i in range(3)];x=q[...,0]-cam['cx'];y=q[...,1]-cam['cy'];e=np.exp(z);c,s=np.cos(r),np.sin(r);return np.stack([cam['cx']+e*(c*x-s*y),cam['cy']+e*(s*x+c*y)+up],-1)
def calm(p,sim,cam):   # film -> calm picture: no roll, no zoom, no nodding
    r,z,up=[sim[...,i] for i in range(3)];x=p[...,0]-cam['cx'];y=p[...,1]-cam['cy']-up;e=np.exp(-z);c,s=np.cos(r),np.sin(r);return np.stack([cam['cx']+e*(c*x+s*y),cam['cy']+e*(-s*x+c*y)],-1)
SD=np.array([.05,.035,.035,.01,.02,14.])   # how much a camera may turn, slide, travel, roll, zoom and nod from one frame to the next before it has to be argued for
def solve(track,cam,near,fps):
    """track[t]: x,y,x',y' from frame t-1 to t. near: how far away the people stand. Returns turn, place and picture changes for every frame."""
    T=len(track);yaw=np.zeros(T);C=np.zeros((T,2));sim=np.zeros((T,3));ok=0;err=[];k=30/fps;last=np.zeros(6)
    for t in range(1,T):
        m=np.asarray(track[t] or [],float).reshape(-1,4)
        if len(m)<8:yaw[t]=yaw[t-1]+last[0]*.7;C[t]=C[t-1];sim[t]=sim[t-1];last=last*.7;continue
        a,b=m[:,:2],m[:,2:];mv=np.median(b-a,0)
        if np.hypot(*mv)>1.2:q=np.linalg.norm(b-a,axis=1)>.35;a,b=a[q],b[q]   # writing on the screen does not move with the room
        n=calm(a,sim[t-1],cam);F=level(n,cam);fl=(n[:,1]-cam['cy'])/cam['f']*np.cos(cam['tilt'])+np.sin(cam['tilt'])>.02;fl&=F[:,2]<1.45*near;X=np.where(fl[:,None],F,level(n,cam,3.*near))
        w0=np.where(fl,1.,.5);x=np.zeros(6);x[0]=-mv[0]/cam['f']
        def res(x):
            Y=X-np.array([x[1],0,x[2]]);return bend(flat(spin(Y,-x[0]),cam),sim[t-1]+x[3:],cam)-b
        for it in range(8):
            r=res(x);d=np.linalg.norm(r,axis=1);sc=max(.4,1.5*np.median(d));w=np.sqrt(w0/(1+(d/sc)**2)**2)/.6;J=np.zeros((2*len(r),6));e=np.array([1e-4,1e-3,1e-3,1e-4,1e-4,.05])
            for i in range(6):q=x.copy();q[i]+=e[i];J[:,i]=((res(q)-r)/e[i]*w[:,None]).ravel()
            A=J.T@J+np.diag(1/(SD*k)**2);g=J.T@(r*w[:,None]).ravel()+x/(SD*k)**2;s=np.linalg.solve(A,g);x=x-s
            if np.abs(s/SD).max()<1e-3:break
        err.append(np.median(np.linalg.norm(res(x),axis=1)));c,s_=np.cos(yaw[t-1]),np.sin(yaw[t-1]);yaw[t]=yaw[t-1]+x[0];C[t]=C[t-1]+[x[1]*c+x[2]*s_,-x[1]*s_+x[2]*c];sim[t]=sim[t-1]+x[3:];last=x;ok+=1
    if ok<.5*(T-1):return None
    n=.07*fps;return dict(yaw=soft(yaw,n),at=soft(C,n),sim=soft(sim,n),err=float(np.median(err)))
def room(Y,st,t=slice(None)):
    """Level camera places (T,...,3) into the room that stands still."""
    k=(slice(None),)+(None,)*(Y.ndim-2);X=spin(Y,st['yaw'][t][k]);o=st['at'][t];X[...,0]+=o[:,0][k];X[...,2]+=o[:,1][k];return X
def back(X,st):
    k=(slice(None),)+(None,)*(X.ndim-2);Y=X.copy();Y[...,0]-=st['at'][:,0][k];Y[...,2]-=st['at'][:,1][k];return spin(Y,-st['yaw'][k])
def still(p,st,cam):
    """Speed in the picture of a point that should be on the floor, with the camera's own movement taken out. p: (T,2) calm picture."""
    G=room(level(p,cam)[:,None],st)[:,0];T=len(p);nx=np.r_[1:T,T-1];Q=G[nx];q=flat(back(Q[:,None],st),cam)[:,0]-p;d=q[:-1];return np.r_[d[:1],(d[1:]+d[:-1])/2,d[-1:]] if T>2 else q
