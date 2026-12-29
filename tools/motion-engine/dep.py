import sys,json,numpy as np;from audit import Truth;from flick import final
for pre in sys.argv[1:]:
    o=[]
    for n in('diff','same','ang','twin','miss','deep'):
        S=Truth(n);P=json.load(open(f'{pre}{n}.json'))['people'];T=min(S.T,len(P[0]['pos']));h=[final(P[i])('hips')[:T] for i in(0,1)];e=(h[1]-h[0])-(S.hip(1)-S.hip(0))[:T];v=np.concatenate([np.linalg.norm(np.diff(h[i]-S.hip(i)[:T],axis=0),axis=1) for i in(0,1)])*100
        o.append(f"{n} depth {np.abs(e[:,2]).mean():.2f} p95 {np.percentile(np.abs(e[:,2]),95):.2f} body lurch p99 {np.percentile(v,99):.1f}cm")
    print(pre,*o,sep='\n  ')
