"""Real captured fighters (Carnegie Mellon, free for all uses) as joint places in metres, 30 frames a second. x right... y up."""
import numpy as np,glob,os,re,sys
D='/home/claude/mocap/cmu/una-dinosauria-cmu-mocap/data'
NM=dict(hips='Hips',chest='Spine1',neck='Neck1',head='Head',leftUpperArm='LeftArm',leftLowerArm='LeftForeArm',leftHand='LeftHand',rightUpperArm='RightArm',rightLowerArm='RightForeArm',rightHand='RightHand',leftUpperLeg='LeftUpLeg',leftLowerLeg='LeftLeg',leftFoot='LeftFoot',leftToes='LeftToeBase',rightUpperLeg='RightUpLeg',rightLowerLeg='RightLeg',rightFoot='RightFoot',rightToes='RightToeBase')
def read(p,fps=30):
    L=open(p).read().splitlines();m=next(i for i,l in enumerate(L) if l.startswith('MOTION'));J=[];st=[]
    for l in L[:m]:
        t=l.split()
        if not t:continue
        if t[0] in('ROOT','JOINT','End'):J.append([t[1] if t[0]!='End' else (J[-1][0]+'End'),st[-1] if st else -1,None,[]]);cur=len(J)-1
        elif t[0]=='{':st.append(cur)
        elif t[0]=='}':st.pop()
        elif t[0]=='OFFSET':J[st[-1]][2]=np.array(t[1:],float)
        elif t[0]=='CHANNELS':J[st[-1]][3]=t[2:]
    dt=float(L[m+2].split()[-1]);M=np.array([l.split() for l in L[m+3:] if l.strip()],float);k=max(1,round(1/dt/fps));M=M[1::k];T=len(M);G=[];P=[];c=0
    for nm,p_,o,ch in J:
        R=np.tile(np.eye(3),(T,1,1));tr=np.tile(o,(T,1))
        for a in ch:
            v=M[:,c];c+=1
            if 'pos' in a:tr=tr.copy();tr[:,'XYZ'.index(a[0])]=v
            else:
                r=np.radians(v);C,S=np.cos(r),np.sin(r);O,Z=np.ones(T),np.zeros(T);m_={'X':[[O,Z,Z],[Z,C,-S],[Z,S,C]],'Y':[[C,Z,S],[Z,O,Z],[-S,Z,C]],'Z':[[C,-S,Z],[S,C,Z],[Z,Z,O]]}[a[0]];R=R@np.moveaxis(np.array(m_),2,0)
        if p_<0:G.append(R);P.append(tr)
        else:G.append(G[p_]@R);P.append(P[p_]+np.einsum('tij,j->ti',G[p_],o))
    ix={j[0]:i for i,j in enumerate(J)};X={k:P[ix[v]] for k,v in NM.items()};X['leftTip']=P[ix['LeftHandIndex1']] if 'LeftHandIndex1' in ix else X['leftHand']
    l=np.median(np.linalg.norm(X['leftUpperLeg']-X['leftLowerLeg'],axis=1)+np.linalg.norm(X['leftLowerLeg']-X['leftFoot'],axis=1)+np.linalg.norm((X['leftUpperArm']+X['rightUpperArm']-X['leftUpperLeg']-X['rightUpperLeg'])/2,axis=1));s=1.24/l
    return {k:v*s for k,v in X.items()}
def files():return sorted(glob.glob(D+'/*/*.bvh'))
if __name__=='__main__':
    un=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
    for f in files():
        X=read(f);n=os.path.basename(f)[:-4];T=len(X['hips']);h=np.stack([X['leftHand'],X['rightHand']]);v=np.linalg.norm(np.gradient(h,axis=1),axis=2)*30;ft=np.linalg.norm((X['leftFoot']-X['rightFoot'])[:,[0,2]],axis=1);sh=np.linalg.norm(X['leftUpperArm']-X['rightUpperArm'],axis=1).mean()
        print(n,'sec %.0f'%(T/30),'hand peak m/s',np.percentile(v,99,axis=1).round(1),'feet apart %.2f'%np.median(ft),'shoulders %.2f'%sh,'hips high %.2f'%np.median(X['hips'][:,1]),'kick high %.2f'%max(X['leftFoot'][:,1].max(),X['rightFoot'][:,1].max()))
