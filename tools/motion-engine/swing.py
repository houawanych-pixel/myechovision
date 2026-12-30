"""Known-answer fights filmed again with a camera that swings and slides: the exact same tracked points, seen by the moved camera, with noisy floor spots to follow."""
import sys,json,numpy as np;sys.path[:0]=['../webpy'];import runall,space,engine,stage
from flick import final
from audit import Truth
rng=np.random.default_rng(1)
for n in sys.argv[1:]:
    base=json.loads(engine.solve(json.dumps(runall.payload(n))));cam=dict(base['camera']);T=len(base['people'][0]['px']);t=np.arange(T)/30
    st=dict(yaw=np.radians(14)*np.sin(t*1.1),at=np.stack([.35*np.sin(t*.7),.0*t],1),sim=np.zeros((T,3)))
    mid=np.array(cam['mid']);D=float(np.median([np.median(-(np.array(p['pos'])[:,0,2]*p['metre']+mid[2])) for p in base['people']]))
    F=np.c_[rng.uniform(-5,5,900),np.zeros(900),rng.uniform(1,9,900)];B=np.c_[rng.uniform(-9,9,900),rng.uniform(.4,3,900),np.full(900,3*D)];X=np.r_[F,B]
    pr=np.stack([stage.flat(stage.back(X[None],{k:v[i:i+1] for k,v in st.items()}),cam)[0] for i in range(T)]);tr=[[]]
    for i in range(1,T):
        ok=((pr[i-1]>5)&(pr[i-1]<[955,715])&(pr[i]>5)&(pr[i]<[955,715])).all(1);k=np.where(ok)[0];k=rng.permutation(k)[:110];tr.append((np.c_[pr[i-1][k],pr[i][k]]+rng.normal(0,.3,(len(k),4))).round(1).ravel().tolist())
    d=runall.payload(n)
    for p in d['people']:
        for i,f in enumerate(p['looks']):
            for q in f:
                x=np.array(q['px'],float);Y=stage.level(x[:,:2],cam,D);x[:,:2]=stage.flat(stage.back(Y[None],{k:v[i:i+1] for k,v in st.items()}),cam)[0];q['px']=x.tolist()
        p.pop('outline',None)
    S=Truth(n)
    for nm,q in(('still camera',None),('moving, not followed',d),('moving, followed',dict(d,track=tr))):
        if q is None:
            q=runall.payload(n);[p.pop('outline',None) for p in q['people']]
        R=json.loads(engine.solve(json.dumps(q)));L=[];
        if nm=='moving, followed':print('   turn error deg %.1f'%np.degrees(np.abs((np.array(R['camera']['go']['yaw'])-R['camera']['go']['yaw'][0])-(st['yaw']-st['yaw'][0])).mean()),'slide error cm %.0f'%(100*np.abs(np.array(R['camera']['go']['at'])[:,0]-st['at'][:,0]).mean()))
        for k,p in enumerate(R['people']):
            at=final(p);A=(at('leftUpperLeg')+at('rightUpperLeg'))/2;B=(S.X['leftUpperLeg'][:,k]+S.X['rightUpperLeg'][:,k])/2;m=min(len(A),len(B));a,b=A[:m,[0,2]],B[:m,[0,2]];a0,b0=a-a.mean(0),b-b.mean(0);U,_,V=np.linalg.svd(a0.T@b0);r=U@np.diag([1,np.sign(np.linalg.det(U@V))])@V;L.append(np.linalg.norm(a0@r-b0,axis=1).mean())
        print(n,nm,'path across the floor off by cm',np.round(100*np.array(L),1))
