import sys,copy,numpy as np;sys.path[:0]=['../webpy'];import engine,space
from nsolve import load
d=load('nA',676);q=dict(d,cuts=[],track=d['track'][0:73],people=[{k:v[0:73] for k,v in p.items()} for p in d['people']])
l=space.leap
def leap(b,p,fps):
    T=len(b.P)-1;Y=np.asarray(p['world'])[:T,[23,24],1].mean(1);A=np.asarray(p['world'])[:T,[27,28],1];st=np.asarray(p['state'])[:T];s=1 if np.corrcoef(Y,-np.asarray(p['px'])[:T,[23,24],1].mean(1))[0,1]>0 else -1
    print('plant L',''.join(map(str,np.asarray(b.plant[0]).astype(int))));print('plant R',''.join(map(str,np.asarray(b.plant[1]).astype(int))));print('hipY',np.round(s*Y[::3],2));print('ankY',np.round((s*A).min(1)[::3],2));print('own hip',np.round(b.at('hips')[::3,1],2));print('st hips',''.join(map(str,st[:,23])))
    r=l(b,p,fps);print('LEAP',r);return r
space.leap=leap
engine.shot(q)
