import sys,json,cv2,numpy as np
n,fr,cols=sys.argv[1],[int(x) for x in sys.argv[2].split(',')],int(sys.argv[3]);d=json.load(open(f'../rigs/shot2/{n}.json'));R=json.load(open(f'g_{n}.json')) if len(sys.argv)>4 else None;c=cv2.VideoCapture(f'../rigs/{n}.mp4');o=[];i=0
B=[(11,13),(13,15),(12,14),(14,16),(11,12),(23,24),(11,23),(12,24),(23,25),(25,27),(24,26),(26,28)];C=[(75,75,255),(255,140,60),(80,220,80),(0,220,255),(255,0,255)]
while 1:
    ok,f=c.read()
    if not ok:break
    if i in fr:
        for k,L in enumerate(d['looks']):
            for m,q in enumerate(sorted(L[i] or [],key=lambda q:q.get('cost',0))[:4][::-1]):
                P=np.array(q['px'],float)
                for a,b in B:cv2.line(f,tuple(P[a,:2].astype(int)),tuple(P[b,:2].astype(int)),C[(k*2+m)%5] if len(d['looks'])==1 else C[k],2)
            O=d['outline'][k][i]
        if R:
            for k,p in enumerate(R['people']):
                P=np.array(p['px'][i],float);s=p['state'][i]
                for a,b in B:cv2.line(f,tuple(P[a,:2].astype(int)),tuple(P[b,:2].astype(int)),(255,255,255) if s[b]==0 else (120,120,120),4)
        cv2.putText(f,str(i),(8,40),0,1.2,(255,255,255),3);o.append(cv2.resize(f,None,fx=.55,fy=.55))
    i+=1
while len(o)%cols:o.append(o[0]*0)
cv2.imwrite('/tmp/w.jpg',np.vstack([np.hstack(o[k:k+cols]) for k in range(0,len(o),cols)]))
print(type(O),str(O)[:200])
