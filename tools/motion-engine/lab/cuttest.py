"""One known fight, filmed by three cameras, cut from one to the next every two seconds. Does every camera end up where it truly stood, and do the fighters stay whole?"""
import sys,json,pickle,numpy as np;sys.path[:0]=['../webpy'];import engine,runall
from audit import YAW,rot
from flick import final
def build(plan,step=60):
    D={n:runall.payload(n) for n in set(plan)};T=min(len(D[n]['people'][0]['looks']) for n in D);d={k:v for k,v in D[plan[0]].items() if k!='people'};cuts=[k*step for k in range(1,len(plan)) if k*step<T-15];T=min(T,len(plan)*step);P=[]
    for i in(0,1):
        q={}
        for key in('looks','outline'):q[key]=[D[plan[min(t//step,len(plan)-1)]]['people'][i][key][t] for t in range(T)]
        P.append(q)
    d['people']=P;d['cuts']=cuts;return d
if __name__=='__main__':
    plan=sys.argv[1].split(',');d=build(plan);R=json.loads(engine.solve(json.dumps(d)));json.dump(R,open('g_cut.json','w'));wr=lambda a:(a+180)%360-180
    for x,n in zip(R['camera']['shots'],plan):print(n,x['t0'],x['t1'],'turn ours %.0f truth %.0f'%(np.degrees(x['turn']),wr(YAW[plan[0]]-YAW[n])),'or',wr(YAW[n]-YAW[plan[0]]),'leftover %.2f m'%x['gap'])
    g=json.load(open(plan[0]+'.json'));A=[];B=[]
    for i in(0,1):
        at=final(R['people'][i]);X={k:rot(np.array([p[i][k][2:] for p in g]),YAW[plan[0]]) for k in g[0][0]};h=at('hips');A.append(h);B.append((X['leftUpperLeg']+X['rightUpperLeg'])[:len(h)]/2)
    A,B=np.stack(A),np.stack(B)[:,:len(A[0])];k=(A[0]-A[1])[:,[0,2]];q=(B[0]-B[1])[:,[0,2]];an=np.degrees(np.arctan2(k[:,0]*q[:,1]-k[:,1]*q[:,0],(k*q).sum(1)));print('direction from one fighter to the other, error per shot',[round(float(np.median(an[x['t0']:x['t1']+1]))) for x in R['camera']['shots']]);print('jump of the hips over a cut, cm',[[round(float(np.linalg.norm(A[i,c]-A[i,c-1])*100)) for i in(0,1)] for c in d['cuts']])
