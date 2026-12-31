import sys,json,copy,numpy as np;sys.path[:0]=['../webpy'];import engine,space,whole,strike,match,down
d=whole.build();a,b=860,940;q=dict(d,cuts=[],track=d['track'][a:b],people=[{k:copy.deepcopy(v[a:b]) for k,v in p.items()} for p in d['people']])
S=lambda n,b_:print(n,'feet',np.round(np.minimum(b_.at('leftFoot')[:,1],b_.at('rightFoot')[:,1])[34:56:2],2),'hips',np.round(b_.at('hips')[34:56:2,1],2))
for m,f in((space,'limits'),(space,'physics'),(space,'ground')):
    o=getattr(m,f)
    def g(b_,*x,_o=o,_f=f,**k):S('before '+_f,b_);r=_o(b_,*x,**k);S(' after '+_f,b_);return r
    setattr(m,f,g)
o1=engine.one
def one(*x,**k):
    r=o1(*x,**k);i=r[1];pl=i['plant'];print('plant',[ ''.join(str(int(v)) for v in np.asarray(p)[30:58]) for p in (pl if isinstance(pl,(list,tuple,np.ndarray)) else [pl])]);return r
engine.one=one
if __name__=='__main__':
    r=engine.shot(q)
    for b_ in r[1]:S('final',b_)
