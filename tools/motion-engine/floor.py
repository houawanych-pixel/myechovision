"""Do planted feet stay on one spot of the real floor? Film points of a standing foot put back on the floor, with and without the camera's movement. And how well the finished body lands back on the film."""
import json,sys,numpy as np;sys.path[:0]=['../webpy'];import stage
from rigid import runs,soft
def spots(n,pre='g_'):
    G=json.load(open(f'{pre}{n}.json'));cam=G['camera'];go={k:np.array(v) for k,v in cam['go'].items()};out=[]
    for p in G['people']:
        px=np.array(p['px']);st=np.array(p['state']);T=len(px)
        for f in((27,29,31),(28,30,32)):
            q=soft(px[:,f].mean(1),3);c=stage.calm(q,go['sim'],cam);v=np.linalg.norm(stage.still(c,go,cam),axis=1)*30/900;low=q[:,1]>px[:,[27,28],1].max(1)-40;on=(v<.3)&(st[:,f[0]]==0)&low
            for a,b in runs(on):
                if b-a<12:continue
                A=stage.room(stage.level(c,cam)[:,None],go)[a:b,0][:,[0,2]];B=stage.level(q,cam)[a:b][:,[0,2]];S=lambda X:float(np.linalg.norm(X-np.median(X,0),axis=1).mean());out.append((b-a,S(A),S(B)))
    return G,cam,go,np.array(out)
for n in sys.argv[1:]:
    G,cam,go,o=spots(n);w=o[:,0];r=[]
    for p in G['people']:
        nm=p['qn'];X=np.array(p['px3']);P=np.array(p['px']);s=np.array(p['state'])
        for a,j in(('leftFoot',27),('rightFoot',28),('leftUpperArm',11),('rightUpperArm',12),('leftLowerLeg',25),('rightLowerLeg',26)):r+=list(np.linalg.norm(X[:len(P),nm.index(a)]-P[:,j],axis=1)[s[:len(X),j]==0])
    print(n,'tilt %.0f high %.2f'%(np.degrees(cam['tilt']),cam['h']),'turn %d..%d deg'%tuple(np.degrees([go['yaw'].min(),go['yaw'].max()])),'travel',np.ptp(go['at'],0).round(2),'zoom %.2f..%.2f'%tuple(np.exp([go['sim'][:,1].min(),go['sim'][:,1].max()])),'fit %.2f px'%go['err'],'| stands',len(o),'wander cm: with camera %.1f, as if fixed %.1f'%(100*(o[:,1]*w).sum()/w.sum(),100*(o[:,2]*w).sum()/w.sum()),'| body back on film off by px',np.median(r).round(1),np.percentile(r,90).round(1))
