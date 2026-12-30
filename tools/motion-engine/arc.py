"""Round kicks from above: how far the foot swings out to the side of the straight line between where it leaves the floor and where it lands (cm), and how far hips turn (deg)."""
import sys,json,numpy as np;from audit import Truth;from flick import final
f2=[1,0,1]
def bulge(X,h,a,t):
    p=(X-h)[a:t+1]*f2;c=p[-1]-p[0];L=np.linalg.norm(c)+1e-9;c/=L;n=np.cross([0,1,0],c);s=(p-p[0])@n;return s[np.abs(s).argmax()]*100,L*100
def yaw(l,r,a,t):
    d=(l-r)*f2;y=np.unwrap(np.arctan2(d[:,2],d[:,0]));return np.degrees(y[t]-y[a])
if __name__=='__main__':
    for pre in sys.argv[1:]:
        for n in('diff','same','ang','twin','miss','deep'):
            S=Truth(n);P=json.load(open(f'{pre}{n}.json'))['people'];o=[]
            for q in S.strikes():
                if 'kick' not in q['kind']:continue
                i,k,t=q['who'],q['limb'],q['peak'];a=max(0,t-14);at=final(P[i]);b0,_=bulge(S.X[k][:,i],S.hip(i),a,t);b1,_=bulge(at(k),at('hips'),a,t);o.append(f"{q['kind'].split()[0]} swing {b1:.0f} (true {b0:.0f}) hips {yaw(at('leftUpperLeg'),at('rightUpperLeg'),a,t):.0f} ({yaw(S.X['leftUpperLeg'][:,i],S.X['rightUpperLeg'][:,i],a,t):.0f})")
            print(pre,n,' | '.join(o))
