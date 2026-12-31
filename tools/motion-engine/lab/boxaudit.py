"""Real captured fighters as the judge. Limb directions, and above all the view from above: where hands, elbows, knees and feet are against the body. usage: boxaudit.py prefix..."""
import sys,json,os,numpy as np
from flick import final
from audit import IX,BN,an,U,rot
VIEW=dict(bxa=0,bxb=28,bxk=0)
def score(n,pre):
    g=json.load(open(n+'.json'));X={k:rot(np.array([[p[k][2:] for p in f] for f in g]),VIEW[n]) for k in g[0][0]};R=json.load(open(f'{pre}{n}.json'));o={}
    A=lambda k,v:o.setdefault(k,[]).append(v)
    for i,p in enumerate(R['people']):
        at=final(p);T=min(len(g),len(p['px']));st=np.array(p['state'])[:T];mid=lambda q,a,b:(q(a)+q(b))/2;tr=lambda k:X[k][:T,i];me=lambda k:at(k)[:T]
        for a,b in BN:
            e=an(me(b)-me(a),tr(b)-tr(a));arm='Arm' in a;A('arms' if arm else 'legs',e);d1,d2=U(me(b)-me(a)),U(tr(b)-tr(a));flip=(np.sign(d1[:,2])!=np.sign(d2[:,2]))&(np.abs(d2[:,2])>.3);A('flip arms' if arm else 'flip legs',flip*100.)
        for part,base in((('leftHand','rightHand'),('leftUpperArm','rightUpperArm')),(('leftLowerArm','rightLowerArm'),('leftUpperArm','rightUpperArm')),(('leftLowerLeg','rightLowerLeg'),('leftUpperLeg','rightUpperLeg')),(('leftFoot','rightFoot'),('leftUpperLeg','rightUpperLeg'))):
            nm={'Hand':'hands','LowerArm':'elbows','LowerLeg':'knees','Foot':'feet'}[part[0][4:]]
            for k in part:d=(me(k)-mid(me,*base))-(tr(k)-mid(tr,*base));A('above '+nm,100*np.linalg.norm(d[:,[0,2]],axis=1))
        A('hips face',an((me('leftUpperLeg')-me('rightUpperLeg'))*[1,0,1],(tr('leftUpperLeg')-tr('rightUpperLeg'))*[1,0,1]));A('chest face',an((me('leftUpperArm')-me('rightUpperArm'))*[1,0,1],(tr('leftUpperArm')-tr('rightUpperArm'))*[1,0,1]))
    return {k:float(np.mean(np.concatenate(v))) for k,v in o.items()}
if __name__=='__main__':
    for pre in sys.argv[1:]:
        S=[score(n,pre) for n in VIEW if os.path.exists(f'{pre}{n}.json')]
        for q in [*S,{k:np.mean([s[k] for s in S]) for k in S[0]}]:print(pre,' '.join(f'{k} {v:.1f}' for k,v in q.items()))
