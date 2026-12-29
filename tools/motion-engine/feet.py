import json,sys,numpy as np;from audit import Truth
for pre in('b4/g_','g_'):
    lo=[];pl=[];er=[]
    for n in ('1','3','4','5','diff','same','ang','twin','miss'):
        G=json.load(open(f'g_{n}.json'))['people'];R=json.load(open(f'{pre}{n}.json'))['people']
        for i,r in enumerate(R):
            X=np.array(r['pos'],float)*r['metre'];L,Q=[X[:,r['names'].index(k)] for k in('leftFoot','rightFoot')];lo.append(np.minimum(L[:,1],Q[:,1])<.065)
            for s in G[i]['steps']:pl.append(np.abs((L if s['foot']=='left' else Q)[s['t0']:s['t1']+1,1]-.095))
        if n[0] not in '12345':
            S=Truth(n)
            # stance length and direction between a person's own feet at planted moments, against the truth
            for i,r in enumerate(R):
                X=np.array(r['pos'],float)*r['metre'];T=min(S.T,len(X));d=(X[:T,r['names'].index('leftFoot')]-X[:T,r['names'].index('rightFoot')])[:,[0,2]];t=(S.X['leftFoot'][:T,i]-S.X['rightFoot'][:T,i])[:,[0,2]];er.append(np.linalg.norm(d-t,axis=1)*100)
    print(pre,'sunk frames %.1f%%'%(np.concatenate(lo).mean()*100),'standing foot off the floor by %.1f cm, worst 5%% %.1f'%(np.concatenate(pl).mean()*100,np.percentile(np.concatenate(pl),95)*100),'foot-to-foot placement error vs truth %.0f cm (median %.0f)'%(np.concatenate(er).mean(),np.median(np.concatenate(er))))
