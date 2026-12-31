"""How bent are the elbows (180 = straight arm)? Finished body, and seen from above, against the tracked arm and against real captured fighters."""
import sys,json,numpy as np;sys.path[:0]=['../webpy']
from flick import final
from brain import bent
import cmu,school
def stats(v):return 'typical %3.0f  bent end %3.0f  straight end %3.0f  straight(>150) %2.0f%%'%(np.median(v),np.percentile(v,10),np.percentile(v,90),100*(v>150).mean())
if __name__=='__main__':
    for pre in sys.argv[1:]:
        for k in(0,1):
            for s in('left','right'):
                E=[];A=[];L=[]
                for n in '12345':
                    at=final(json.load(open(f'{pre}{n}.json'))['people'][k]);S,B,H=[at(s+x) for x in('UpperArm','LowerArm','Hand')];e=bent(S,B,H);E.append(e);f=np.array([1,0,1]);A.append(bent(S*f,B*f,H*f))
                    L.append(n+':%d'%np.median(e))
                print(pre,['her','his'][k],s,'|',stats(np.concatenate(E)),'| from above',stats(np.concatenate(A)),'|',*L)
    E=[]
    for q in school.FIGHT:
        X=cmu.read(school.path(q));E+=[bent(X[s+'UpperArm'],X[s+'LowerArm'],X[s+'Hand']) for s in('left','right')]
    print('real fighters',stats(np.concatenate(E)))
