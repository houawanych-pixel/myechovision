"""Legs no body could make. Knee: which way it points against the pelvis and against the toes; how far it bends; how far the thigh goes out to the side or back."""
import json,sys,numpy as np
from flick import final
un=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9);D=np.degrees
def leg(at,s):
    H,K,A=[at(s+j) for j in('UpperLeg','LowerLeg','Foot')]
    T_=None
    for nm in('ToeBase','Toes'):
        try:T_=at(s+nm);break
        except Exception:pass
    l=at('leftUpperLeg');r=at('rightUpperLeg');side=un(l-r);up=un(at('chest')-at('hips'));fwd=un(np.cross(side,up))
    th=un(K-H);sh=un(A-K);bend=D(np.arccos(np.clip((th*sh).sum(1),-1,1)));ax=un(np.cross(sh,th));e=un(A-H);pole=un((K-H)-e*((K-H)*e).sum(1,keepdims=True))
    # neutral knee front for this thigh: pelvis forward carried along with the thigh
    dn=-up;c=(dn*th).sum(1,keepdims=True);v=np.cross(dn,th);f=fwd+np.cross(v,fwd)+np.cross(v,np.cross(v,fwd))/(1+c+1e-6)
    kf=un(-(sh-th*(th*sh).sum(1,keepdims=True)));twist=D(np.arccos(np.clip((kf*un(f)).sum(1),-1,1)));out=D(np.arcsin(np.clip((th*side).sum(1)*(1 if s=='left' else -1),-1,1)));back=D(np.arctan2(-(th*fwd).sum(1),-(th*up).sum(1)))
    toe=np.full(len(H),0.)
    if T_ is not None:
        t=un(T_-A);k2=un(-(sh*1)+0);tf=un(t-sh*(t*sh).sum(1,keepdims=True));toe=D(np.arccos(np.clip((tf*un(th-sh*(th*sh).sum(1,keepdims=True))).sum(1),-1,1)));
    return dict(bend=bend,twist=twist,out=out,back=back,toe=toe)
def bad(q):b=q['bend'];return dict(knee=(b>25)&(q['twist']>65),foot=(b>25)&(q['toe']>60),wide=(q['out']>65)|(q['out']<-40),back=(q['back']>45)&(q['back']<150),fold=b>150)
if __name__=='__main__':
    for pre in sys.argv[1:]:
        tot={};n=0;L=[]
        for c in '12345':
            G=json.load(open(f'{pre}{c}.json'))['people']
            for i,P in enumerate(G):
                at=final(P)
                for s in('left','right'):
                    q=leg(at,s);B=bad(q);hid=np.array(P['state'])[:,27 if s=='left' else 28]>0;n+=len(hid)
                    for k,v in B.items():
                        tot.setdefault(k,[0,0]);tot[k][0]+=int((v&hid).sum());tot[k][1]+=int((v&~hid).sum())
                    any_=np.any(list(B.values()),0);t=0
                    while t<len(any_):
                        if any_[t]:
                            e=t
                            while e<len(any_) and any_[e]:e+=1
                            if e-t>3:L.append((c,'her his'.split()[i],s,t,e-1,'hid' if hid[t:e].mean()>.5 else 'seen',[k for k,v in B.items() if v[t:e].mean()>.4],{k:int(np.median(q[k][t:e])) for k in q}))
                            t=e
                        t+=1
        print(pre,'leg-frames',n,'hidden/seen',tot)
        if pre=='g_':[print('  ',x) for x in L]
