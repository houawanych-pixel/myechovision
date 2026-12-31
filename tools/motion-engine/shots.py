"""A film that jumps from camera to camera. Every shot is solved with its own camera; then the shots are laid into one room: the fighters did not move while the camera
was swapped, so where they stand and which way they face at the end of one shot and the start of the next says where the new camera is."""
import numpy as np
import space
from space import Body,soft
from rigid import runs
SPIN=lambda X,a:np.stack([X[...,0]*np.cos(a)+X[...,2]*np.sin(a),X[...,1],-X[...,0]*np.sin(a)+X[...,2]*np.cos(a)],-1)
STILL=1.2
KEY=[('hips',3.),('leftUpperLeg',2.),('rightUpperLeg',2.),('leftUpperArm',2.),('rightUpperArm',2.),('head',1.),('leftFoot',1.),('rightFoot',1.),('leftHand',.4),('rightHand',.4)]
def bridge(b,gone,fps,mate=None):
    """Somebody who is out of the picture for a while keeps his distance and side from the other person, from where he was last seen to where he turns up again. The camera moves away from him, he does not ride along with it."""
    T=len(b.P)-1;gone=np.asarray(gone)[:T].copy()
    for a,z in runs(~gone):   # a glimpse between two gaps is mostly a mistake
        if z-a<.3*fps and a>0 and z<T:gone[a:z]=True
    G=[(a,z) for a,z in runs(gone) if z-a>=.25*fps and not(a==0 and z>=T)]
    if not G:return []
    J=b.J;root=next(q for q,j in enumerate(J) if j[1]<0);R=locals_(b);X=b.P[1:,root].copy();F=(mate.at('hips')/b.u*[1,0,1]) if mate is not None else np.zeros((T,3));X=X-F;e=max(1,int(.1*fps))
    for a,z in G:
        l,r=a-1-e if a>e else None,z+e if z+e<T else None;l=a-1 if a>0 and l is None else l;r=z if z<T and r is None else r
        for t in range((l+1) if l is not None else 0,r if r is not None else T):
            h=0. if r is None else 1. if l is None else (t-l)/(r-l);h=h*h*(3-2*h);p,q=(r if l is None else l),(l if r is None else r);Rn=slerp(R[p],R[q],np.full(len(J),h));X[t]=X[p]*(1-h)+X[q]*h
            for i,j in enumerate(J):
                if j[3]:c=b.col[i]+sum('pos' in z_ for z_ in j[3]);b.M[t+1,c:c+3]=b.e(Rn[i])
            b.M[t+1,b.col[root]:b.col[root]+3]=X[t]+F[t]
    b.fk();return G
def split(d,cuts):
    n=len(d['people'][0]['looks']);e=[0,*[c for c in sorted(set(cuts)) if 0<c<n],n];o=[]
    for a,b in zip(e,e[1:]):
        q={k:v for k,v in d.items() if k not in('people','track','cuts')};q['people']=[{k:(v[a:b] if isinstance(v,list) and len(v)==n else v) for k,v in p.items()} for p in d['people']]
        for p in q['people']:
            if p.get('fix'):p['fix']=dict(pins=[dict(x,f=x['f']-a) for x in p['fix'].get('pins') or [] if a<=x['f']<b],swaps=[dict(x,**{'from':max(0,x['from']-a),'to':min(b,x['to']+1)-1-a}) for x in p['fix'].get('swaps') or [] if x['from']<b and x['to']>=a])
        if d.get('track'):t=list(d['track'][a:b]);t[0]=[];q['track']=t
        o.append((a,b,q))
    return o
def fit(A,B,w):
    """Turn and slide on the floor that carry B onto A. Doubtful points count less every round."""
    k=np.ones(len(w))
    for _ in range(15):
        v=w*k;v=v/v.sum();a,b=v@A,v@B;p,q=A-a,B-b;t=np.arctan2((v*(q[:,2]*p[:,0]-q[:,0]*p[:,2])).sum(),(v*(q[:,0]*p[:,0]+q[:,2]*p[:,2])).sum());R=SPIN(q,t);r=np.linalg.norm((R-p)[:,[0,2]],axis=1);k=1/(1+(r/.15)**2)
    return t,(a-SPIN(b,t))*[1,0,1],float(np.sqrt((v*r*r).sum()))
def ends(b,at_end,fps,T):
    """Where every key point is at the cut itself, half a frame past the last one seen, and how far to believe it: a still body tells more than one that is flying."""
    n=max(3,int(.17*fps));o=[];f=[]
    for k,_ in KEY:
        X=b.at(k);X=X[-n:] if at_end else X[:n];t=np.arange(len(X))-(len(X)-.5 if at_end else -.5);c=np.polyfit(t,X,1) if len(X)>2 else np.stack([X[0]*0,X.mean(0)]);o.append(c[1]);f.append(1/(1+(np.linalg.norm(c[0])*fps/STILL)**2))
    v=b.at('chest')-b.at('hips');v=v[-n:] if at_end else v[:n];up=float((v[:,1]/(np.linalg.norm(v,axis=1)+1e-9)).min());return np.array(o),np.array(f)*(.15+.85*np.clip((up-.5)/.35,0,1))
def slerp(A,B,w):
    R=np.swapaxes(A,-1,-2)@B;c=np.clip((np.trace(R,axis1=-2,axis2=-1)-1)/2,-1,1);an=np.arccos(c);ax=np.stack([R[...,2,1]-R[...,1,2],R[...,0,2]-R[...,2,0],R[...,1,0]-R[...,0,1]],-1);ax/=np.linalg.norm(ax,axis=-1,keepdims=True)+1e-9;K=np.zeros(R.shape);x,y,z=np.moveaxis(ax,-1,0)
    K[...,0,1],K[...,0,2],K[...,1,0],K[...,1,2],K[...,2,0],K[...,2,1]=-z,y,z,-x,-y,x;a=(an*w)[...,None,None];return A@(np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K)
def locals_(b):
    """Every joint's own turn, per frame (T,J,3,3)."""
    G=b.G[1:];L=G.copy()
    for i,j in enumerate(b.J):
        if j[1]>=0:L[:,i]=np.swapaxes(G[:,j[1]],-1,-2)@G[:,i]
    return L
def join(d,solved,fps,write,quat,read,crowd,W,H):
    """solved: per shot (a, b, result, bodies, which people, cam, style). One result for the whole film."""
    N=len(d['people']);T=solved[-1][1];good=[s for s in solved if s[3]]
    if not good:return dict(people=[dict(tracked=0,total=T) for _ in range(N)],swaps=[])
    place={};first=good[0];place[first[0]]=(0.,np.zeros(3));info=[dict(t0=first[0],t1=first[1]-1,cam=first[5],turn=0.,move=[0,0,0],gap=0.)];prev=first
    seen={i:(first,k) for k,i in enumerate(first[4])}   # where each person was last seen
    for s in good[1:]:
        A,B,w=[],[],[]
        for k,i in enumerate(s[4]):
            if i not in seen:continue
            q,j=seen[i];t,m=place[q[0]];old=(s[0]-q[1])/fps;(ea,fa),(eb,fb)=ends(q[3][j],True,fps,T),ends(s[3][k],False,fps,T);A.append(SPIN(ea,t)+m);B.append(eb);w.append(np.array([x for _,x in KEY])*fa*fb*np.exp(-old/1.5))
        if A:t,m,g=fit(np.concatenate(A),np.concatenate(B),np.concatenate(w))
        else:t,m=place[prev[0]];g=9.
        place[s[0]]=(t,m);info.append(dict(t0=s[0],t1=s[1]-1,cam=s[5],turn=round(float(t),5),move=[round(float(x),4) for x in m],gap=round(g,3)));prev=s
        for k,i in enumerate(s[4]):seen[i]=(s,k)
    out=[];BD=[];live=[]
    for i in range(N):
        parts=[(s,s[4].index(i)) for s in good if i in s[4]]
        if not parts:out.append(dict(tracked=0,total=T));continue
        s0,k0=max(parts,key=lambda x:x[0][1]-x[0][0]);J=s0[3][k0].J;u=float(np.average([s[3][k].u for s,k in parts],weights=[s[1]-s[0] for s,_ in parts]));nJ=len(J);root=next(q for q,j in enumerate(J) if j[1]<0)
        R=np.full((T,nJ,3,3),np.nan);X=np.full((T,3),np.nan);low=np.full(T,np.nan);plant=[np.zeros(T,bool),np.zeros(T,bool)];ft=[q for q,j in enumerate(J) if 'Foot' in j[0] or 'Toe' in j[0]]
        for s,k in parts:
            b=s[3][k];t,m=place[s[0]];L=locals_(b);c,sn=np.cos(t),np.sin(t);L[:,root]=np.array([[c,0,sn],[0,1,0],[-sn,0,c]])@L[:,root];R[s[0]:s[1]]=L;X[s[0]:s[1]]=SPIN(b.P[1:,root]*b.u,t)+m;low[s[0]:s[1]]=b.P[1:,ft,1].min(1)*b.u
            for q,pl in zip(plant,getattr(b,'plant',None) or ()):q[s[0]:s[1]]=np.asarray(pl)[:s[1]-s[0]]
        ok=np.isfinite(X[:,0]);n=max(2,int(.13*fps))
        for a,b_ in runs(~ok):   # not in this shot: carry on from the last sight to the next
            l,r=a-1,b_
            for t in range(a,b_):
                h=0. if r>=T else 1. if l<0 else (t-l)/(r-l);h=h*h*(3-2*h);p,q=(r if l<0 else l),(l if r>=T else r);R[t]=slerp(R[p],R[q],np.full(nJ,h));X[t]=X[p]*(1-h)+X[q]*h;low[t]=low[p]*(1-h)+low[q]*h
        for s in good[1:]:   # over the cut itself: what is left of the difference is shared by a few frames on both sides
            c=s[0]
            if c<1 or c>=T or not(ok[c-1] and ok[c]):continue
            Ra,Rb,dx=R[c-1].copy(),R[c].copy(),X[c]-X[c-1];an=np.degrees(np.arccos(np.clip((np.trace(np.swapaxes(Ra,-1,-2)@Rb,axis1=-2,axis2=-1)-1)/2,-1,1)));easy=float(np.clip((60-np.mean(np.sort(an)[-12:]))/25,0,1))*(np.linalg.norm(dx)<.45)
            for e in range(n):
                h=.5*(1-(e+.5)/n)**1.5*easy;m=.5*(1-(e+.5)/n)*(np.linalg.norm(dx)<.6)
                if c+e<T:R[c+e]=slerp(R[c+e],Ra,np.full(nJ,h));X[c+e]-=dx*m
                if c-1-e>=0:R[c-1-e]=slerp(R[c-1-e],Rb,np.full(nJ,h));X[c-1-e]+=dx*m
        src=s0[3][k0];M=np.zeros((T+1,src.M.shape[1]));M[0]=src.M[0];B=Body(J,M,u);M[1:,B.col[root]:B.col[root]+3]=X/u
        for q,j in enumerate(J):
            if not j[3]:continue
            c=B.col[q]+sum('pos' in z for z in j[3]);
            for t in range(T):M[t+1,c:c+3]=B.e(R[t,q])
        B.fk();up=low-B.P[1:,ft,1].min(1)*u;B.shift(np.c_[0*up,soft(up,.05*fps),0*up]);B.plant=plant;BD.append(B);live.append(i)
        r={};res=[(s,s[2]['people'][i]) for s,_ in parts]
        for k in('state','px','rawpx','conf','headheld'):
            z=[None]*T
            for s,p in res:z[s[0]:s[1]]=p[k]
            last=next(v for v in z if v is not None)
            for t in range(T):
                if z[t] is None:z[t]=[2]*33 if k=='state' else [0.]*33 if k=='conf' else 1 if k=='headheld' else last
                else:last=z[t]
            r[k]=z
        p=s0[2]['people'][i];r.update({k:p[k] for k in('fps','no_legs','names','parents','height','rest','qn')},tracked=int(ok.sum()),total=T,metre=u,tall=p['tall']*u/src.u);keep=[k for k,j in enumerate(J) if j[0]!='Site'];L=p['bvh'].splitlines();m=next(k for k,l in enumerate(L) if l.startswith('MOTION'));L[m+1]=f'Frames: {T+1}'
        r.update(bvh=write(L,m,B.M,fps),pos=np.round(B.P[1:],3).tolist(),q=np.round(quat(B.G[:,keep])[1:],5).tolist(),steps=space.steps(B,fps));Y=np.stack([B.at(J[k][0]) for k in keep],1);r['px3']=np.round(on_film(info,Y),1).tolist();r['mind']=p['mind'];out.append(r)
    E=[]
    for s in good:
        t,m=place[s[0]]
        for e in s[2]['hits']:e=dict(e,t=e['t']+s[0],t3=e['t3']+s[0],at=[round(float(x),3) for x in SPIN(np.array(e['at'],float),t)+m]);E.append(e)
    for k,(i,b) in enumerate(zip(live,BD)):
        o=min((x for j,x in enumerate(BD) if j!=k),key=lambda x:np.linalg.norm((x.at('hips')-b.at('hips'))[:,[0,2]],axis=1).mean(),default=None);L=[dict(e,a=live.index(e['a']),b=live.index(e['b'])) for e in E if e['a'] in live and e['b'] in live];q=read(b,o,L,k,fps);out[i]['mind']=dict(out[i]['mind'],**{x:v for x,v in q.items()})
        for e,l in zip([e for e in E if e['a'] in live and e['b'] in live],L):
            for x in('name','with'):
                if x in l:e[x]=l[x]
    sw=[]
    for s in good:   # who is who, put right inside one shot, ends with that shot
        for t_,x,y in s[2].get('swaps') or []:sw+=[(int(t_)+s[0],x,y)]+([(s[1],x,y)] if s[1]<T else [])
    return dict(people=out,swaps=sw,camera=dict(plain(first[5]),shots=[dict(x,cam=plain(x['cam'])) for x in info]),hits=E,inside=crowd(BD))
def plain(c):return dict(c,go={k:(np.round(v,5).tolist() if k!='err' else v) for k,v in c['go'].items()}) if c.get('go') else c
def on_film(info,Y):
    """Points in the shared room (T,n,3) back to the picture, through whichever camera was running."""
    o=np.zeros(Y.shape[:2]+(2,))
    for k,x in enumerate(info):
        a,b=x['t0'],(info[k+1]['t0'] if k+1<len(info) else len(Y));a=0 if k==0 else a;c=x['cam'];n=x['t1']+1-x['t0'];ix=np.clip(np.arange(a,b)-x['t0'],0,n-1);Z=SPIN(Y[a:b]-np.array(x['move']),-x['turn']);cc=c
        if c.get('go'):cc=dict(c,go={k_:(np.asarray(v)[ix] if k_!='err' else v) for k_,v in c['go'].items()})
        o[a:b]=space.project(cc,Z)
    return o
