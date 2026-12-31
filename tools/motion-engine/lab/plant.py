"""Feet that truly stand still (from the true motion, not our detector): how far does ours wander, float or sink meanwhile? cm. And the support foot during each kick."""
import sys,json,numpy as np;from audit import Truth,PLAN;from flick import final;from rigid import runs,soft
for pre in sys.argv[1:]:
    W=[];SP=[];HT=[];mx=[];SUP=[]
    for n in('diff','same','ang','twin','miss'):
        S=Truth(n);P=json.load(open(f'{pre}{n}.json'))['people']
        for i in(0,1):
            at=final(P[i])
            for k in('leftFoot','rightFoot'):
                X=S.X[k][:,i];v=np.linalg.norm(np.gradient(soft(X,3),axis=0),axis=1)*30;Y=at(k);T=min(len(X),len(Y))
                for a,b in runs((v[:T]<.12)&(X[:T,1]<np.percentile(X[:,1],40)+.02)):
                    if b-a<8:continue
                    y=Y[a:b,[0,2]];c=np.median(y,0);W.append(np.linalg.norm(y-c,axis=1));mx.append(np.ptp(y,axis=0).max());SP.append(np.linalg.norm(np.diff(y,axis=0),axis=1));HT.append(np.abs(Y[a:b,1]-.095))
        for i,kind,a,b in PLAN:
            if 'kick' in kind:
                st=S.strikes();s=[q for q in st if q['kind']==kind and q['who']==i][0];o='leftFoot' if s['limb']=='rightFoot' else 'rightFoot';y=final(P[i])(o)[max(0,s['peak']-8):s['peak']+8];q=S.X[o][max(0,s['peak']-8):s['peak']+8,i];SUP.append((np.ptp(y[:,[0,2]],axis=0).max(),np.ptp(q[:,[0,2]],axis=0).max()))
    C=np.concatenate;print(pre,'wander mean %.1f cm, worst per stand (median) %.1f, slide %.2f cm/frame, off floor %.1f | support foot travel during kicks %.0f cm (true %.0f)'%(C(W).mean()*100,np.median(mx)*100,C(SP).mean()*100,C(HT).mean()*100,np.mean([s[0] for s in SUP])*100,np.mean([s[1] for s in SUP])*100))
