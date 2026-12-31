import json,cv2,numpy as np,sys
R=json.load(open(sys.argv[1]));k=int(sys.argv[2]);E=[tuple(map(int,x.split('-'))) for x in sys.argv[3].split(',')];p=R['people'][k];P=np.array(p['px3']);st=np.array(p['state']);raw=np.array(p['px'],float)
F=sorted({f for a,b in E for f in np.linspace(a-4,b+4,5).astype(int)});G={};c=cv2.VideoCapture('r30.mp4');i=0
while i<=F[-1]:
    f=c.read()[1]
    if i in F:G[i]=f
    i+=1
rows=[]
for a,b in E:
    r=[]
    for t in np.linspace(a-4,b+4,5).astype(int):
        f=G[t];g=f.copy();q=lambda m:tuple(P[t][p['qn'].index(m)].astype(int));cx,cy=P[t][p['qn'].index('chest')].astype(int)
        for s,col in(('left',(0,255,255)),('right',(255,140,60))):
            for u,v in(('UpperArm','LowerArm'),('LowerArm','Hand')):cv2.line(g,q(s+u),q(s+v),col,7)
        S=230;H,W=f.shape[:2];x=int(np.clip(cx-S,0,W-2*S));y=int(np.clip(cy-S,0,H-2*S));m=np.vstack([f[y:y+2*S,x:x+2*S],g[y:y+2*S,x:x+2*S]]);cv2.putText(m,'%d %d%d'%(t,st[t,15],st[t,16]),(8,36),0,1.1,(255,255,255),3);r.append(cv2.resize(m,(230,460)))
    rows.append(np.hstack(r))
n=2
while len(rows)%n:rows.append(rows[0]*0)
cv2.imwrite('/tmp/f.jpg',np.vstack([np.hstack(rows[j:j+n]) for j in range(0,len(rows),n)]))
