import sys,json,io,contextlib,numpy as np;sys.path[:0]=['../webpy'];import engine,space,whole,runall
from nsolve import load
l0=space.leap;tag='?'
def leap(b,p,fps):
    r=l0(b,p,fps)
    if r:print('LEAP',tag,r,file=sys.stderr)
    return r
space.leap=leap
tag='nC';R=json.loads(engine.solve(json.dumps(load('nC',1024))));json.dump(R,open('g_nC.json','w'))
for tag in 'diff same ang twin deep miss'.split():
    with contextlib.redirect_stdout(io.StringIO()):runall.run(tag)
tag='whole';R=json.loads(engine.solve(json.dumps(whole.build())));json.dump(R,open('g_whole.json','w'))
p=R['people'][0];x=np.array(p['px3']);y=np.array(p['px'],float);q=p['qn'].index('chest');print([(t,round(x[t,q,1]-y[t,[11,12],1].mean())) for t in(890,893,896,899,902,906,912)])
