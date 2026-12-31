import sys,traceback;sys.path[:0]=['../webpy'];import engine,shots
from nsolve import load
d=load('nA',676);print(d['cuts'],[sum(bool(x) for x in p['looks']) for p in d['people']])
for a,b,q in shots.split(d,d['cuts']):
    try:r,BD,live,cam=engine.shot(q);print(a,b,'live',live,'seen',[sum(bool(x) for x in p['looks']) for p in q['people']],'misfit',cam and cam['misfit'],'leaps',[getattr(x,'leaps',None) for x in BD])
    except Exception:print(a,b,traceback.format_exc()[-900:])
