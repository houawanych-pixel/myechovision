"""Independent check on film: does the picture itself move the way a joint moves? Optical flow around the joint against the joint's own step, in cm.
A step of more than 5 cm that the pixels do not show is an unsupported jump. Seen joints only."""
import sys,json,cv2,numpy as np,os,pickle
SH={'1':(0,279),'2':(296,376),'3':(434,579),'4':(594,800),'5':(877,1100)}
def flows(n):
    p=f'flow_{n}.pkl'
    if os.path.exists(p):return pickle.load(open(p,'rb'))
    c=cv2.VideoCapture('r30.mp4');c.set(1,0);D=cv2.DISOpticalFlow_create(1);o=[];q=None
    for i in range(SH[n][1]):
        f=c.read()[1]
        if i<SH[n][0]:continue
        g=cv2.cvtColor(cv2.resize(f[:1280],(360,640),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
        if q is not None:o.append(cv2.resize(D.calc(q,g,None),(180,320)).astype(np.float16)*2)
        q=g
    pickle.dump(o,open(p,'wb'));return o
JT={11:'shoulder',12:'shoulder',13:'elbow',14:'elbow',15:'hand',16:'hand',23:'hip',24:'hip',25:'knee',26:'knee',27:'foot',28:'foot'}
def bad(n,R,key='px'):
    F=flows(n);out=[];tot=0
    for i,r in enumerate(R):
        px=np.array(r[key],float)[:,:,:2];st=np.array(r['state']);H=np.median(np.linalg.norm((px[:,11]+px[:,12]-px[:,23]-px[:,24])/2,axis=1))*3.4
        for j in JT:
            for t in range(len(px)-1):
                if st[t,j] or st[t+1,j]:continue
                tot+=1;d=px[t+1,j]-px[t,j]
                if np.linalg.norm(d)/H*175<5:continue
                x,y=(px[t,j]/4).astype(int);a=F[t][max(0,y-7):y+8,max(0,x-7):x+8].reshape(-1,2).astype(float)   # any nearby part moving that way counts
                if len(a)==0:continue
                e=np.linalg.norm(a-d,axis=1);e=np.percentile(e,12)/H*175
                if e>5 and e>.55*np.linalg.norm(d)/H*175:out.append((n,i,t+1,j,round(float(np.linalg.norm(d)/H*175))))
    return out,tot
def blink(R,m=5):
    """Joints that switch between seen and hidden for a moment: the drawing flickers."""
    k=0;T=0
    for r in R:
        st=np.array(r['state'])[:,list(JT)]>0;T+=len(st)
        for c in st.T:
            e=np.flatnonzero(np.diff(c.astype(int)))+1
            k+=int((np.diff(e)<m).sum())
    return k,T/30
if __name__=='__main__':
    for pre in sys.argv[1:]:
        A=[];N=0;B=0;S=0
        for n in'12345':
            R=json.load(open(f'{pre}{n}.json'))['people'];o,t=bad(n,R);A+=o;N+=t;k,s=blink(R);B+=k;S+=s
        c={}
        for x in A:c[JT[x[3]]]=c.get(JT[x[3]],0)+1
        print(pre,'unsupported steps',len(A),'of',N,c,'| short blinks per person-second %.2f'%(B/S));print('   ',sorted(A,key=lambda x:-x[-1])[:16])
