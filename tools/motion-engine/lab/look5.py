import json,cv2,numpy as np,whole,sys;sys.path[:0]=['../webpy'];import down,choose
d=whole.build();R=json.load(open('g_whole.json'))
F=[281,284,286,288,290,292,507,509,510,511,512,513,514];c=cv2.VideoCapture('r30.mp4');G={};i=0
while i<=F[-1]:
    f=c.read()[1]
    if i in F:G[i]=f
    i+=1
o=[]
for t in F:
    f=G[t]
    for k,col in((0,(60,60,255)),(1,(255,140,60))):
        m=down.unpack(d['people'][k]['outline'],720,1280)[0][t] if t<len(d['people'][k]['outline']) else None
        if m is not None:
            m=np.asarray(m,np.uint8);cs,_=cv2.findContours(cv2.resize(m,(720,1280),interpolation=0),0,1);cv2.drawContours(f,cs,-1,col,4)
    L=d['people'][1]['looks'][t] or []
    for q in L:
        P=np.array(q['px'],float)
        for a,b in((11,13),(13,15)):cv2.line(f,tuple(P[a,:2].astype(int)),tuple(P[b,:2].astype(int)),(0,255,255),max(1,int(6*min(P[a,2],P[b,2]))+1))
        for a,b in((12,14),(14,16)):cv2.line(f,tuple(P[a,:2].astype(int)),tuple(P[b,:2].astype(int)),(0,255,0),max(1,int(6*min(P[a,2],P[b,2]))+1))
    p=R['people'][1]
    print(t,len(L),'conf',np.array(p['conf'])[t][[13,15,14,16]],'st',np.array(p['state'])[t][[13,15,14,16]],'raw',np.array(p['rawpx'])[t][[11,13,15,12,14,16]].astype(int).tolist())
    cv2.putText(f,str(t),(10,150),0,2.4,(255,255,255),5);o.append(cv2.resize(f[250:1150],(288,360)))
while len(o)%7:o.append(o[0]*0)
cv2.imwrite('/tmp/l.jpg',np.vstack([np.hstack(o[:7]),np.hstack(o[7:14])]))
