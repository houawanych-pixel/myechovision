"""Flicker and jolts. A real body cannot leave its path and come back within two frames; that is flicker. Same ruler on the true motion shows how much is real.
usage: flick.py prefix... """
import sys,json,numpy as np
from audit import Truth,BN
J=['hips','head','leftUpperArm','rightUpperArm','leftLowerArm','rightLowerArm','leftHand','rightHand','leftLowerLeg','rightLowerLeg','leftFoot','rightFoot'];TJ=[j for j in J if j!='hips']
def spike(X):   # (T,J,3): how far a frame sits off the straight line between its neighbours, minus what the wider motion explains
    a=X[2:-2]-(X[1:-3]+X[3:-1])/2;b=(X[1:-3]+X[3:-1])/2-(X[:-4]+X[4:])/2;s=np.linalg.norm(a,axis=-1)-np.linalg.norm(b,axis=-1)*.34;return np.maximum(s,0)
def rev(X,m=.008):   # back and forth of more than m within 3 frames, per joint and second
    d=np.diff(X,axis=0);dot=(d[1:]*d[:-1]).sum(-1);n=np.minimum(np.linalg.norm(d[1:],axis=-1),np.linalg.norm(d[:-1],axis=-1));return ((dot<0)&(n>m)).mean()*30
def turn(d):return np.degrees(np.arccos(np.clip((d[1:]*d[:-1]).sum(-1),-1,1)))
U=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
def body(at,f=None):
    X=np.stack([at(j) for j in J],1);s=spike(X);r=X-X[:,:1];w=np.where(s>.025);bones=np.stack([U(at(b)-at(a)) for a,b in BN],1);t=turn(bones);h=(at('leftUpperLeg')-at('rightUpperLeg'));c=(at('leftUpperArm')-at('rightUpperArm'))
    flip=(t[1:-1]>30)&((bones[3:]*bones[:-3]).sum(-1)>np.cos(np.radians(25)))
    return dict(jumps=float((s>.025).mean()*30*len(J)),flicker=float(rev(X)*len(J)),shake_mm=float(np.sqrt((s**2).mean())*1000),depth_shake_mm=float(np.sqrt((spike(X*[0,0,1])**2).mean())*1000),flips=float(flip.sum()/len(X)*30),hip_turn95=float(np.percentile(turn(U(h)),99)),chest_turn95=float(np.percentile(turn(U(c)),99)),root95=float(np.percentile(np.linalg.norm(np.diff(X[:,0],axis=0),axis=1),99)*100)),[(int(a)+2,J[b],round(float(s[a,b])*100,1)) for a,b in zip(*w)]
def final(r):
    P=np.array(r['pos'],float)*r['metre'];return lambda k:P[:,r['names'].index(k)]
def show(t,D):print(f"{t:14s}",' '.join(f"{k} {np.mean([d[k] for d in D]):6.2f}" for k in D[0]))
if __name__=='__main__':
    K=['diff','same','ang','twin','miss','deep'];D=[]
    for n in K:
        S=Truth(n)
        for i in(0,1):D.append(body(lambda k:S.hip(i) if k=='hips' else S.X[k][:,i])[0])
    show('TRUE tests',D)
    for pre in sys.argv[1:]:
        for G,t in((K,'tests'),(list('12345'),'muay thai')):
            D=[];W=[]
            for n in G:
                for i,r in enumerate(json.load(open(f'{pre}{n}.json'))['people']):d,w=body(final(r));D.append(d);W+=[(n,i,*x) for x in w]
            show(pre+' '+t,D);print('    worst',sorted(W,key=lambda x:-x[-1])[:14])
