import sys,json,cv2,numpy as np
n,fr,cols=sys.argv[1],[int(x) for x in sys.argv[2].split(',')],int(sys.argv[3]);R=json.load(open(f'g_{n}.json'));c=cv2.VideoCapture(f'../rigs/{n}.mp4');o=[];i=0
while 1:
    ok,f=c.read()
    if not ok:break
    if i in fr:
        for k,p in enumerate(R['people']):
            col=((75,75,255),(255,140,60))[k];key='px3' if 'px3' in p else None
            if key:
                P=np.array(p['px3'][i]);q=lambda m:tuple(np.clip(P[p['qn'].index(m)],-9999,9999).astype(int))
                for s in('left','right'):
                    w=5 if s=='left' else 2
                    for u,v in(('UpperArm','LowerArm'),('LowerArm','Hand'),('UpperLeg','LowerLeg'),('LowerLeg','Foot')):cv2.line(f,q(s+u),q(s+v),col,w)
                cv2.line(f,q('hips'),q('chest'),col,4);cv2.line(f,q('chest'),q('head'),col,4);cv2.line(f,q('leftUpperArm'),q('rightUpperArm'),col,3)
        cv2.putText(f,str(i),(8,40),0,1.2,(255,255,255),3);o.append(cv2.resize(f,None,fx=.55,fy=.55))
    i+=1
while len(o)%cols:o.append(o[0]*0)
cv2.imwrite('/tmp/w.jpg',np.vstack([np.hstack(o[k:k+cols]) for k in range(0,len(o),cols)]))
