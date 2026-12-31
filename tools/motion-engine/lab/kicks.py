"""Every kick: where the foot is next to the leg or body it hits, seen in the target's own frame, frame by frame. out>0 = on the outer side of the leg, in<0 = between his legs. And how much his hips give."""
import json,sys,numpy as np
from flick import final
U=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
def side(R,a,b,s,f):
    """Foot of a against both legs of b at frames f: nearest leg, and which side of it."""
    A,B=final(R['people'][a]),final(R['people'][b]);F=A(s+'Foot')[f];K=A(s+'LowerLeg')[f];o=[]
    hl,hr=B('leftUpperLeg')[f],B('rightUpperLeg')[f];lat=U((hl-hr)*[1,0,1]);r=[]
    for l,sg in(('left',1),('right',-1)):
        H,N,E=B(l+'UpperLeg')[f],B(l+'LowerLeg')[f],B(l+'Foot')[f]
        best=None
        for p,q in((H,N),(N,E)):
            # closest points of shin (K-F) and his leg segment
            t=np.linspace(0,1,9);P=K[:,None]+(F-K)[:,None]*t[None,:,None];Q=p[:,None]+(q-p)[:,None]*t[None,:,None];D=np.linalg.norm(P[:,:,None]-Q[:,None],axis=3);i=D.reshape(len(f),-1).argmin(1);d=D.reshape(len(f),-1)[np.arange(len(f)),i];v=(P[np.arange(len(f)),i//9]-Q[np.arange(len(f)),i%9]);z=(v*lat).sum(1)*sg
            foot=((F-Q[np.arange(len(f)),i%9])*lat).sum(1)*sg
            if best is None:best=[d,z,foot]
            else:
                m=d<best[0];best=[np.where(m,x,y) for x,y in zip((d,z,foot),best)]
        r.append(best)
    return r
if __name__=='__main__':
    R=json.load(open(sys.argv[1]))
    for e in R['hits']:
        if 'foot' in e['limb'] or 'knee' in e['limb']:
            s=e['limb'].split()[0];f=np.clip(np.arange(e['t3']-5,e['t3']+6),0,len(R['people'][0]['pos'])-1);L,Rr=side(R,e['a'],e['b'],s,f);n=L if L[0].min()<Rr[0].min() else Rr;h=final(R['people'][e['b']])('hips')[f]
            print(e['t3'],'red blue'.split()[e['a']],e['limb'],'on',e['part'],e['sure'],e.get('name'),'| nearest','left' if n is L else 'right','leg gap',(n[0][::2]*100).round().astype(int).tolist(),'shin side',(n[1][::2]*100).round().astype(int).tolist(),'foot side',(n[2][::2]*100).round().astype(int).tolist(),'his hip move cm %.1f'%(np.linalg.norm(h[-1]-h[4])*100))
