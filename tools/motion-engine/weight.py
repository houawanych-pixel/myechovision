"""Gravity check. Frames where someone hangs in the air longer than a throw allows, how fast the body's balance point drops against gravity, and jumps."""
import sys,json,numpy as np;sys.path[:0]=['../webpy']
from flick import final
W=dict(hips=.24,chest=.3,head=.08,leftLowerArm=.05,rightLowerArm=.05,leftUpperLeg=.05,rightUpperLeg=.05,leftLowerLeg=.06,rightLowerLeg=.06,leftFoot=.03,rightFoot=.03)
for pre in sys.argv[1:]:
    fl=0;N=0;ex=0;worst=0;J=[]
    for n in '12345':
        for k,p in enumerate(json.load(open(f'{pre}{n}.json'))['people']):
            a=final(p);C=sum(w*a(j) for j,w in W.items())[:,1];low=np.minimum(a('leftFoot')[:,1],a('rightFoot')[:,1]);ac=(C[4:]-2*C[2:-2]+C[:-4])/4*900/9.81;N+=len(C);ex+=(ac<-1.15).sum();worst=min(worst,ac.min());t=0;hg=low>.135
            while t<len(hg):
                if hg[t]:
                    e=t
                    while e<len(hg) and hg[e]:e+=1
                    c=low[t:e].max()-.095
                    if (e-t)/30>2*np.sqrt(2*(c+.12)/9.81)+.1:fl+=e-t
                    elif e-t>3:J.append((n,k,t,e-1,round(float(c),2)))
                    t=e
                t+=1
    print(pre,'frames',N,'hanging in the air',fl,'| faster than gravity',int(ex),'worst %.1f g'%-worst,'| short hops',J)
