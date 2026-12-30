"""Test films with real captured boxers and kickers. usage: mk_box.py name takeA startA takeB startB seconds"""
import sys,json,numpy as np;sys.path[:0]=['../webpy'];import cmu,engine
un=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
def path(n):s=int(n.split('_')[0]);return f'{cmu.D}/{s:03d}/{n}.bvh'
def clip(n,a,sec):X=cmu.read(path(n));i=int(a*30);return {k:v[i:i+int(sec*30)].copy() for k,v in X.items()}
def turn(X,a,o):
    c,s=np.cos(a),np.sin(a);R=np.array([[c,0,s],[0,1,0],[-s,0,c]]);return {k:(v-o)@R.T for k,v in X.items()}
def face(X):   # where the fighter works towards: where the hands go
    h=(X['leftHand']+X['rightHand'])/2-(X['leftUpperArm']+X['rightUpperArm'])/2;return un(np.median(h*[1,0,1],0))
def land(X):   # 33 landmarks, x right, y down, z away, hips at 0
    T=len(X['hips']);L=np.zeros((T,33,3));S={11:'leftUpperArm',12:'rightUpperArm',13:'leftLowerArm',14:'rightLowerArm',15:'leftHand',16:'rightHand',23:'leftUpperLeg',24:'rightUpperLeg',25:'leftLowerLeg',26:'rightLowerLeg',27:'leftFoot',28:'rightFoot',31:'leftToes',32:'rightToes'}
    for i,n in S.items():L[:,i]=X[n]
    for i,f,t in((29,'leftFoot','leftToes'),(30,'rightFoot','rightToes')):d=un((X[t]-X[f])*[1,0,1]);L[:,i]=X[f]-d*.05-[0,.06,0]
    for t in(31,32):L[:,t]+=(L[:,t]-L[:,t-4])*.35
    up=un(X['head']-X['neck']);lf=un(X['leftUpperArm']-X['rightUpperArm']);fw=un(np.cross(lf,up));lf=np.cross(up,fw);c=X['head']+up*.09
    for i,(a,b,d) in {0:(0,0,.11),1:(.02,.04,.09),2:(.035,.04,.085),3:(.05,.04,.075),4:(-.02,.04,.09),5:(-.035,.04,.085),6:(-.05,.04,.075),7:(.075,.01,0),8:(-.075,.01,0),9:(.025,-.045,.09),10:(-.025,-.045,.09)}.items():L[:,i]=c+lf*a+up*b+fw*d
    for w,e,ids in((15,13,(17,19,21)),(16,14,(18,20,22))):
        d=un(L[:,w]-L[:,e])
        sd=un(np.cross(d,[0,1.,0]));nm_=un(np.cross(sd,d))
        for j,(q,r) in zip(ids,((-.03,.085),(.025,.095),(.035,.05))):L[:,j]=L[:,w]+d*r+(sd*.6+nm_*.8)*q*(1 if w==15 else -1)
    return L*[1,-1,-1]
def person(X,W=960,H=720):
    L=land(X);f=900.;T=len(L);px=np.stack([f*L[...,0]/(6+L[...,2])+W/2,f*(L[...,1]+.9)/(6+L[...,2])+H/2,np.full(L.shape[:2],.99)],-1);w=L-(L[:,[23]]+L[:,[24]])/2
    return dict(looks=[[dict(px=px[t].round(2).tolist(),world=w[t].round(4).tolist())] for t in range(T)])
if __name__=='__main__':
    n,A,a,B,b,sec=sys.argv[1:];a,b,sec=float(a),float(b),float(sec);out=[]
    for k,(q,s,sg) in enumerate(((A,a,1),(B,b,-1))):
        X=clip(q,s,sec);d=face(X);o=np.median(X['hips'],0)*[1,0,1];X=turn(X,np.arctan2(d[2],d[0])-(0 if sg>0 else np.pi),o)
        r=json.loads(engine.solve(json.dumps(dict(w=960,h=720,fps=30,slow=1,people=[person(X)]))));p=r['people'][0]
        P=np.array(p['pos']);i=p['names'].index('hips');m=p['metre'];h=X['hips'];P[...,0]+=(h[0,0]-sg*float(__import__('os').environ.get('GAP','.52')))/m-P[0,i,0];P[...,2]+=h[0,2]/m-P[0,i,2];p['pos']=P.round(4).tolist();p['steps']=[];out.append(p)
    json.dump(dict(people=out,swaps=[],hits=[],inside=[]),open(f'tb_{n}.json','w'));P=[np.array(p['pos'])*p['metre'] for p in out];print(n,[x.shape for x in P],'hips apart',np.linalg.norm((P[0]-P[1])[:,out[0]['names'].index('hips'),::2],axis=1).round(2)[::40])
