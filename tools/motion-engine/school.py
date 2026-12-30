"""What real fighters look like from above, in numbers. Everything measured against the way the fighter works: 0 degrees is towards the opponent."""
import numpy as np,os,sys,cmu
un=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9);D=np.degrees
FIGHT='13_17 13_18 14_01 14_02 14_03 15_13 17_10 79_08 80_10 143_23 144_07 144_08 144_13 144_14 144_20 144_21 144_26 144_27'.split();KICK='135_04 113_13 111_19 141_14 143_24 144_05 144_06 144_09 144_10 74_03 74_04'.split()
def path(n):s=int(n.split('_')[0]);return f'{cmu.D}/{s:03d}/{n}.bvh'
yaw=lambda v:np.arctan2(v[...,0],v[...,2])
wr=lambda a:(a+np.pi)%(2*np.pi)-np.pi
def front(L,R):l=(L-R)*[1,0,1];return un(np.cross(l,[0,1.,0]))   # the way a pair of hips or shoulders faces
def stance(X):
    f=front(X['leftUpperLeg'],X['rightUpperLeg']);c=front(X['leftUpperArm'],X['rightUpperArm']);g=un((X['leftHand']+X['rightHand']-X['leftUpperArm']-X['rightUpperArm'])*[1,0,1]);ft=(X['leftFoot']-X['rightFoot'])*[1,0,1];w=np.linalg.norm(ft,axis=1);sh=np.linalg.norm(X['leftUpperArm']-X['rightUpperArm'],axis=1)
    a=wr(yaw(ft)-yaw(g));lead=np.where(np.cos(a)>0,1,-1);toe=lambda s:wr(yaw(un((X[s+'Toes']-X[s+'Foot'])*[1,0,1]))-yaw(g))
    return dict(width=w/sh.mean(),hips=D(wr(yaw(f)-yaw(g))),chest=D(wr(yaw(c)-yaw(g))),twist=D(wr(yaw(c)-yaw(f))),lead=lead,feet=D(a),ltoe=D(toe('left')),rtoe=D(toe('right')))
if __name__=='__main__':
    for n in FIGHT:
        X=cmu.read(path(n));s=stance(X);v=np.maximum(*[np.linalg.norm(np.gradient(X[h],axis=0),axis=1)*30 for h in('leftHand','rightHand')]);k=v<1.5
        print(n,'calm',k.mean().round(2),'left foot leads %.2f'%(s['lead'][k]>0).mean(),*[f'{q} {np.median(s[q][k]):.0f}' if q!='width' else f'width {np.median(s[q][k]):.1f}' for q in('width','feet','hips','chest','twist','ltoe','rtoe')])
