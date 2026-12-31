import json,sys,numpy as np
from flick import final
U=lambda v:v/np.linalg.norm(v,axis=-1,keepdims=True)
f,rs=sys.argv[1],[int(x) for x in sys.argv[2].split(',')]
R=json.load(open(f));
for k in(0,1):
    p=R['people'][k];at=final(p);h=at('hips');v=U(at('chest')-h);S=np.array(p['state']);print('red blue'.split()[k],[(i,'hip %.2f lean %d knee %d feet %.2f/%.2f'%(h[i,1],np.degrees(np.arccos(v[i,1])),np.degrees(np.arccos(np.clip((U(at('leftUpperLeg')-at('leftLowerLeg'))*U(at('leftFoot')-at('leftLowerLeg'))).sum(1),-1,1)))[i],at('leftFoot')[i,1],at('rightFoot')[i,1]),'hidden legs',int((S[i,25:29]>0).sum())) for i in rs])
