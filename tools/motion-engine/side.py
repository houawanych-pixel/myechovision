"""Which side of the target does each strike land on, in the target's own left/right? + = target's left. Truth beside the engine where it is known."""
import sys,json,numpy as np;from audit import Truth
L={'left hand':'leftHand','right hand':'rightHand','left foot':'leftFoot','right foot':'rightFoot','left knee':'leftLowerLeg','right knee':'rightLowerLeg'}
f2=np.array([1,0,1.])
def lat(tip,lu,ru,lh,rh,ahip):
    c=(lu+ru+lh+rh)/4;s=((lu+lh)-(ru+rh))*f2;s/=np.linalg.norm(s)+1e-9;face=np.cross(s,[0,1,0]);to=(ahip-c)*f2;to/=np.linalg.norm(to)+1e-9
    return float((tip-c)@s)*100,float(np.degrees(np.arccos(np.clip(face@to,-1,1))))
for n in sys.argv[1:]:
    R=json.load(open(f'g_{n}.json'));P=R['people'];S=Truth(n) if n not in'12345' else None
    at=lambda i,k,t:np.array(P[i]['pos'][t][P[i]['names'].index(k)],float)*P[i]['metre']
    K=('leftUpperArm','rightUpperArm','leftUpperLeg','rightUpperLeg')
    for h in R['hits']:
        t=min(h['t3'],len(P[0]['pos'])-1);a,b=h['a'],h['b'];x,y=lat(at(a,L[h['limb']],t),*[at(b,k,t) for k in K],(at(a,K[2],t)+at(a,K[3],t))/2);r=h['limb'].startswith('right');ok='ok ' if (x>-3)==r or abs(x)<3 else 'OTHER SIDE'
        tr=''
        if S and t<S.T:q=lat(S.X[L[h['limb']]][t,a],*[S.X[k][t,b] for k in K],S.hip(a)[t]);tr=f'| TRUE {q[0]:4.0f} cm, turned {q[1]:3.0f}'
        print(f"{n:5s} f{t:3d} {'RB'[a]} {h['limb']:10s} -> {h['part']:14s} {h['sure']:9s} {x:4.0f} cm to target's {'left ' if x>0 else 'right'}, target turned away {y:3.0f} deg  {ok} {tr}")
