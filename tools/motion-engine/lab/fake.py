"""Punches nobody threw: moments when a hand of the 3D body shoots out while the film shows no such thing (hand hidden, out of the picture, or seen staying put)."""
import json,sys,numpy as np
from flick import final
def go(R,fps=30,lim=2.2):
    o=[]
    for k,p in enumerate(R['people']):
        if not p.get('px3'):continue
        at=final(p);px=np.array(p['rawpx'] if 'rawpx' in p else p['px'],float);st=np.array(p['state']);cf=np.array(p['conf']);T=len(st);tr=np.linalg.norm((px[:,11]+px[:,12]-px[:,23]-px[:,24])/2,axis=1)/.5
        for i,s in enumerate(('left','right')):
            sh=at(s+'UpperArm')[-T:];h=at(s+'Hand')[-T:];ex=np.linalg.norm(h-sh,axis=1);k5=np.ones(3)/3;v=np.gradient(np.convolve(np.pad(ex,1,mode='edge'),k5,'valid'))*fps
            t=0
            while t<T:
                if v[t]<.6:t+=1;continue
                b=t
                while b<T and v[b]>.25:b+=1
                go_=ex[min(b,T-1)]-ex[t]
                if go_>.16:
                    w=slice(t,b+1);seen=float(((st[w,15+i]==0)&(cf[w,15+i]>.5)).mean());f=np.linalg.norm(px[:,15+i]-px[:,11+i],axis=1)/np.maximum(tr,1);o.append((k,s,t,b,round(go_,2),round(float(v[w].max()),1),round(seen,2),round(float(f[min(b,T-1)]-f[t]),2),st[w,15+i].max()))
                t=b+1
    return sorted(o,key=lambda x:(x[0],x[2]))
if __name__=='__main__':
    for f in sys.argv[1:]:
        for e in go(json.load(open(f))):print(f,'RED BLUE'.split()[e[0]],e[1],'%.1fs f%d-%d'%(e[2]/30,e[2],e[3]),'reach +%.2f m, %.1f m/s, hand seen %.0f%%, film reach %+.2f'%(e[4],e[5],e[6]*100,e[7]))
