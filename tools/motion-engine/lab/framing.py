"""How far the finished 3D body, seen through the 3D camera, is from the people in the film (pixels, 1280 high)."""
import json,sys,numpy as np
UP=[('leftUpperArm',11),('rightUpperArm',12),('leftLowerArm',13),('rightLowerArm',14),('leftHand',15),('rightHand',16)];LO=[('leftUpperLeg',23),('rightUpperLeg',24),('leftLowerLeg',25),('rightLowerLeg',26),('leftFoot',27),('rightFoot',28)]
def go(R,a=0,b=9999):
    o=[]
    for J in(UP,LO):
        d=[]
        for p in R['people']:
            x=np.array(p['px3'],float);y=np.array(p['px'],float);st=np.array(p['state'])
            for n,j in J:e=np.linalg.norm(x[a:b,p['qn'].index(n)]-y[a:b,j],axis=1);d.append(e[st[a:b,j]==0])
        o.append(np.concatenate(d).mean())
    return o
if __name__=='__main__':
    for f in sys.argv[1:]:
        R=json.load(open(f))
        for s in R['camera'].get('shots') or [dict(t0=0,t1=9999,cam=R['camera'])]:print(f,s['t0'],'upper %.0f lower %.0f'%tuple(go(R,s['t0'],s['t1']+1)),s['cam'].get('misfit'))
