import sys,json,numpy as np;sys.path[:0]=['../webpy'];import engine,legs,space
from nsolve import load
d=load('nC',1024);T=(66,68,70,71,72,74,76)
up=lambda a,b:np.degrees(np.arcsin(np.clip((b-a)[...,1]/np.linalg.norm(b-a,axis=-1),-1,1)))
def w33(n,w):print(n,'thigh up',np.round([-up(w[t,24],w[t,26]) for t in T]),'shin',np.round([-up(w[t,26],w[t,28]) for t in T]))
o=engine.many
def many(*a):
    r=o(*a);w33('chosen',r[1]['world']);w33('steady',r[1]['steady']);return r
engine.many=many
for nm in('refine',):
    f=getattr(engine,nm)
    def g(*a,_f=f,**k):r=_f(*a,**k);w33('refine',r[0]);return r
    setattr(engine,nm,g)
lm=engine.landmarks_to_bvh
c=legs.clean
def body(n,J,M,P=None):
    import inspect
def cl(J,M,*a,**k):
    import mocapy
    f=lambda n,M:None
    r=c(J,M,*a,**k)
    names=[j[0] for j in J];P0=legs.fk(J,M)[0] if hasattr(legs,'fk') else None
    for n,P in(('bvh in',P0),('legs.clean',r[1])):
        if P is None:continue
        g=lambda x:P[:,names.index(x)];print(n,'thigh up',np.round([up(g('rightUpperLeg')[t+1],g('rightLowerLeg')[t+1]) for t in T]),'shin',np.round([up(g('rightLowerLeg')[t+1],g('rightFoot')[t+1]) for t in T]))
    return r
legs.clean=cl
r=engine.shot(d)
b=r[1][0];print('final',np.round([up(b.at('rightUpperLeg')[t],b.at('rightLowerLeg')[t]) for t in T]))
p=r[0]['people'][0];cam=r[3];print({k:(np.round(v,3) if np.ndim(v)<1 else np.shape(v)) for k,v in cam.items() if not isinstance(v,(dict,str))});go=cam['go'];print({k:(np.shape(v)) for k,v in go.items()})
for t in T:print(t,{k:np.round(np.asarray(v)[t],3).tolist() for k,v in go.items() if np.shape(v)[:1]==(120,)})
