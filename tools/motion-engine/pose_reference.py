"""The pose model itself, without a person finder in front. We say where to look (centre, size, which way is up)."""
import numpy as np,cv2,onnxruntime as o
sg=lambda x:1/(1+np.exp(-np.clip(x,-30,30)))
class Pose:
    def __init__(s,f):
        op=o.SessionOptions();op.intra_op_num_threads=1;s.s=o.InferenceSession(f,op);s.calls=0
    def __call__(s,rgb,c,size,rot=0.,flip=False,paint=None):
        """c: centre in pixels. size: side of the square. rot: degrees the body leans clockwise from upright."""
        k=256/size;M=cv2.getRotationMatrix2D((float(c[0]),float(c[1])),rot,k);M[:,2]+=128-np.array(c);im=cv2.warpAffine(rgb,M,(256,256),flags=cv2.INTER_AREA if k<.6 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
        if k<.6:   # shrink cleanly
            q=int(np.ceil(.6/k));M2=M*q;im=cv2.resize(cv2.warpAffine(rgb,M2,(256*q,256*q),borderMode=cv2.BORDER_CONSTANT),(256,256),interpolation=cv2.INTER_AREA)
        if paint is not None:im=paint(im,M)
        if flip:im=im[:,::-1]
        s.calls+=1;r=s.s.run(None,{'input_1':(im.astype(np.float32)/255)[None]});L=r[0].reshape(39,5).copy();hm=r[3][0];Q=r[4].reshape(39,3).copy()
        for i in range(39):   # sharpen each point with its own heat map
            y,x=int(L[i,1]/4),int(L[i,0]/4)
            if not(0<=x<64 and 0<=y<64):continue
            a,b,e,d=max(0,y-3),min(64,y+4),max(0,x-3),min(64,x+4);h=sg(hm[a:b,e:d,i])
            if h.max()>=.5:w=h/h.sum();yy,xx=np.mgrid[a:b,e:d];L[i,0]=(w*xx).sum()*4;L[i,1]=(w*yy).sum()*4
        v=np.minimum(sg(L[:,3]),sg(L[:,4]));S=r[2][0,...,0];A=I2=None   # does the model's own outline of the body back these points up?
        J=cv2.invertAffineTransform(M);C=L[:,:2].copy();C2=C.copy();C2[:,0]=256-C[:,0] if flip else C[:,0];full=C2@J[:,:2].T+J[:,2];inside=lambda q:0<=q[0]<rgb.shape[1] and 0<=q[1]<rgb.shape[0]
        def back(a,b,ts):
            n=k_=0
            for t in ts:
                q=C[a]*(1-t)+C[b]*t;x,y=int(q[0]),int(q[1])
                if 0<=x<256 and 0<=y<256 and inside(full[a]*(1-t)+full[b]*t):n+=1;k_+=S[y,x]>0
            return n,k_
        g=[back(a,b,(0,.3,.6,1)) for a,b in((11,23),(12,24),(11,24),(12,23))];n=sum(x[0] for x in g);trunk=sum(x[1] for x in g)/n if n>3 else 1.
        for a,b in((13,15),(14,16),(25,27),(26,28)):
            n,h=back(a,b,(0,.25,.5,.75,1))
            if n>2 and h/n<.4:v[[b]+[x for x in range(33) if x in({15:(17,19,21),16:(18,20,22),27:(29,31),28:(30,32)}[b])]]*=.3;v[a]*=.6
        p=L[:,:3].copy()
        if flip:p[:,0]=256-p[:,0];Q[:,0]*=-1
        I=cv2.invertAffineTransform(M);xy=p[:,:2]@I[:,:2].T+I[:,2];B=I[:,:2]*k;Q[:,:2]=Q[:,:2]@B.T
        if flip:
            SW=np.array([0,4,5,6,1,2,3,8,7,10,9,12,11,14,13,16,15,18,17,20,19,22,21,24,23,26,25,28,27,30,29,32,31,33,34,35,36,37,38]);xy,Q,v,p=xy[SW],Q[SW],v[SW],p[SW]
        # the outline of the body, laid back on the film at small size (long side 160)
        H_,W_=rgb.shape[:2];g=max(H_,W_)/160;X_,Y_=np.meshgrid((np.arange(round(W_/g))+.5)*g,(np.arange(round(H_/g))+.5)*g);u_=M[0,0]*X_+M[0,1]*Y_+M[0,2];v_=M[1,0]*X_+M[1,1]*Y_+M[1,2];u_=255-u_ if flip else u_;ok=(u_>=0)&(u_<256)&(v_>=0)&(v_<256);mk=np.where(ok,sg(S[np.clip(v_,0,255).astype(int),np.clip(u_,0,255).astype(int)]),-1).astype(np.float16)
        return dict(mask=mk,px=xy[:33],aux=xy[33:35],z=p[:33,2]/k,vis=v[:33],world=Q[:33],score=float(r[1][0,0]),trunk=float(trunk))
