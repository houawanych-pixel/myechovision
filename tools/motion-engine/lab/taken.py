import numpy as np,whole,json
N=np.linalg.norm
def segd(p,a,b):
    d=b-a;u=np.clip((p-a)@d/(d@d+1e-6),0,1);return N(p-a-u*d)
d=whole.build();np.set_printoptions(precision=2,suppress=True)
def tab(k,fr):
    for t in fr:
        A,B=d['people'][k]['looks'][t],d['people'][1-k]['looks'][t]
        if not A or not B:print(t,'none',len(A or []),len(B or []));continue
        O=np.median([np.array(q['px'],float) for q in B],0);s=N(O[[11,12],:2].mean(0)-O[[23,24],:2].mean(0))/.3
        for q in A:
            P=np.array(q['px'],float);r=[]
            for i in(0,1):
                sh,e,w=P[11+i,:2],P[13+i,:2],P[15+i,:2];best=(9,)
                for a,b in((23,25),(25,27),(24,26),(26,28),(27,31),(28,32),(11,13),(13,15),(12,14),(14,16)):
                    u=O[b,:2]-O[a,:2];v=w-e;c=abs(u@v)/(N(u)*N(v)+1e-6);m=max(segd(w,O[a,:2],O[b,:2]),0)/s;best=min(best,(round(m,2),(a,b),round(segd(e,O[a,:2],O[b,:2])/s,2),round(c,2),round(min(O[a,2],O[b,2]),2)))
                r.append(('LR'[i],best,'v%.2f'%min(P[13+i,2],P[15+i,2]),'reach%.2f'%(N(w-sh)/s)))
            print(t,*r)
tab(1,[286,288,290,509,512,514,589,591,593,595]);print('real');tab(1,[318,712,780,997])
