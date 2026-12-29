"""Do fast strikes stay fast? Peak speed of the striking hand or foot relative to the hips, against the truth (tests) or against the version named first (film)."""
import sys,json,numpy as np;from audit import Truth;from flick import final;from ref import REF
sp=lambda X:np.linalg.norm((X[2:]-X[:-2])/2,axis=1)*30
for pre in sys.argv[1:]:
    R=[];lag=[]
    for n in('diff','same','ang','twin','miss'):
        S=Truth(n);P=json.load(open(f'{pre}{n}.json'))['people']
        for q in S.strikes():
            i,k,t=q['who'],q['limb'],q['peak'];a,b=max(0,t-14),min(S.T,t+8);at=final(P[i]);u=sp((at(k)-at('hips'))[a:b]);v=sp((S.X[k][:,i]-S.hip(i))[a:b]);R.append(u.max()/v.max());lag.append(abs(int(u.argmax())-int(v.argmax())))
    F=[]
    for n,a,b,i,kind,_ in REF:
        P=json.load(open(f'{pre}{n}.json'))['people'][i];at=final(P);F.append(max(sp((at(k)-at('hips'))[max(0,a-8):b+3]).max() for k in(('leftHand','rightHand') if kind=='hand' else ('leftFoot','rightFoot'))))
    print(pre,'strike peak speed / true: median %.2f (from %.2f to %.2f), peak off by %.1f frames | film strikes mean peak %.2f m/s'%(np.median(R),min(R),max(R),np.mean(lag),np.mean(F)))
