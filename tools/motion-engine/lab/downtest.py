import sys,json,numpy as np;sys.path[:0]=['../webpy']
from flick import final
import audit
N=['UpperLeg','LowerLeg','Foot'];U=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
def go(n,pre):
    g=json.load(open(n+'.json'));X={k:audit.rot(np.array([[p[k][2:] for p in q] for q in g]),audit.YAW[n]) for k in g[0][0]};P=json.load(open(f'{pre}g_{n}.json'))['people'][1];at=final(P);X['hips']=(X['leftUpperLeg']+X['rightUpperLeg'])/2;X['chest']=(X['leftUpperArm']+X['rightUpperArm'])/2
    L=U(X['chest'][:,1]-X['hips'][:,1])[:,1]<.3;Tn=min(len(L),len(at('hips')));L=L[:Tn];o=[]
    our=U(at('chest')-at('hips'))[:Tn,1]<.3
    for s in('left','right'):
        for a,b in((s+'UpperLeg',s+'LowerLeg'),(s+'LowerLeg',s+'Foot')):
            d=U(at(b)-at(a))[:Tn];t=U(X[b][:Tn,1]-X[a][:Tn,1]);o.append(np.degrees(np.arccos(np.clip((d*t).sum(1),-1,1)))[L])
    print(n,pre or 'new','truly lying',L.sum(),'ours lying',our.sum(),'thigh/shin L, R error',[round(float(x.mean())) for x in o if len(x)])
if __name__=='__main__':
    for n in sys.argv[2:]:go(n,sys.argv[1] if sys.argv[1]!='-' else '')
