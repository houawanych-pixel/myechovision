"""Before and after on real film: overlap, head snaps, planted-foot slide, legs drawn on top of each other, bone length wobble, fit to the picture."""
import sys,json,numpy as np;sys.path[:0]=['../webpy'];import space
from rigid import soft,runs
class B:
    def __init__(s,r):s.X=np.array(r['pos'],float)*r['metre'];s.P=np.zeros((len(s.X)+1,1));s.n=r['names']
    def at(s,k):return s.X[:,s.n.index(k)]
def head(r):
    p=np.array(r['px']);T=len(p);q=np.array(r['q'],float)[:,[n for n in r['names'] if n!='Site'].index('head')];d=np.abs((q[1:]*q[:-1]).sum(1)).clip(0,1);return int((np.degrees(2*np.arccos(d))>25).sum())
def one(pre,n):
    R=json.load(open(f'{pre}{n}.json'));P=[B(r) for r in R['people']];w=np.maximum(space.inside(P[0],P[1])[0],space.inside(P[1],P[0])[0]);sl=[];mg=[];wb=[];fit=[]
    for r,b in zip(R['people'],P):
        px=np.array(r['px']);st=np.array(r['state']);H=np.median(np.linalg.norm((px[:,11]+px[:,12]-px[:,23]-px[:,24])/2,axis=1))*3.4
        for s,j in(('leftFoot',27),('rightFoot',28)):
            v=np.linalg.norm(np.gradient(soft(px[:,j],3),axis=0),axis=1)*30/H;y=b.at(s);pl=(v<.2)&(st[:,j]==0)&(y[:,1]<np.percentile(y[:,1],30)+.06);d=np.linalg.norm(np.diff(y[:,[0,2]],axis=0),axis=1)
            for a,c in runs(pl):
                if c-a>6:sl+=list(d[a+1:c-2])
        mg.append(np.mean((np.linalg.norm(px[:,25]-px[:,26],axis=1)<.05*H)&(np.linalg.norm(px[:,27]-px[:,28],axis=1)<.05*H)))
        for a,c in space.SEG and [('leftUpperLeg','leftLowerLeg'),('leftLowerLeg','leftFoot'),('rightUpperLeg','rightLowerLeg'),('rightLowerLeg','rightFoot'),('leftUpperArm','leftLowerArm'),('leftLowerArm','leftHand')]:l=np.linalg.norm(b.at(a)-b.at(c),axis=1);wb.append(np.ptp(l)/l.mean())
        q=np.array(r['px3']);ix=[(r['names'].index(k),j) for k,j in(('leftLowerLeg',25),('rightLowerLeg',26),('leftFoot',27),('rightFoot',28),('leftHand',15),('rightHand',16))];nm=[x for x in r['names']]
        fit.append(np.median([np.linalg.norm(q[:,a]-px[:,j],axis=1)[st[:,j]==0].mean()/H*100 for a,j in ix if (st[:,j]==0).any()]))
    return dict(overlap=f'{np.mean(w>.03)*100:.0f}% worst {w.max()*100:.0f}cm',snaps=[head(r) for r in R['people']],slide_cm=round(np.mean(sl)*100,2) if sl else None,legs_merged=f'{np.mean(mg)*100:.0f}%',bone_wobble=f'{max(wb)*100:.2f}%',fit_pct=round(float(np.mean(fit)),1))
for n in sys.argv[1:]:
    for pre in('p3_','g_'):print(n,'before' if pre=='p3_' else 'now   ',one(pre,n))
