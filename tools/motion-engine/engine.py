"""Hova clip2motion engine for the browser. The page does the tracking; this turns it into clean motion.
Source: github.com/houawanych-pixel/hova-clip2motion. Solver: Mocapy (MIT)."""
import json
import numpy as np
import legs
from refine import refine
import choose,rigid,space,outline,brain,down,shots,match,strike
from mocapy.detect.mediapipe_detect import Detector
import mocapy.solve.head as head
from mocapy.pipeline import landmarks_to_bvh

def level(fr):
    """Undo a constant forward/back lean caused by the camera angle."""
    v=np.array([(f[0][11]+f[0][12]-f[0][27]-f[0][28])/2 for f in fr if f])
    t=np.clip(np.median(np.arctan2(v[:,2],-v[:,1])),-.45,.45);c,s=np.cos(t),np.sin(t)
    R=np.array([[1,0,0],[0,c,-s],[0,s,c]])
    return R.T if abs((R@[0,-c,s])[2])>1e-6 else R

head._PITCH-=.4   # the face points sit about 23 degrees low when read from the 3D landmarks; measured on known heads

def legs_hidden(F,film=None,H=1):
    """Were the legs outside the picture (or hidden) for most of the clip? Asked of the film itself: in the steadied picture of a moving camera the feet can be anywhere."""
    if film is not None:return np.mean([film[i,27:29,1].min()>.97*H or f[3][25:29].max()<.35 for i,f in enumerate(F) if f])>.6
    v=[f[1][27:29,1].min()>.97 or f[3][25:29].max()<.35 for f in F if f];return np.mean(v)>.6

def stand(F,W,H,fps):
    """Legs we never saw: stand on both feet instead of guessing. Upper body and hips stay as tracked."""
    T=[t for t,f in enumerate(F) if f];mid=lambda q:(q[11]+q[12]-q[23]-q[24])/2
    k=np.median([np.linalg.norm(mid(F[t][0])) for t in T])/.5;px=np.median([np.linalg.norm(mid(F[t][1])[:2]*[W,H]) for t in T])/(.5*k)
    ac=np.array([F[t][0][23]-F[t][0][24] for t in T]);ac[:,1]=0;ac=legs.smooth(ac,int(fps*1.5));ac/=np.linalg.norm(ac,axis=1,keepdims=True)+1e-9
    base={h:np.median([F[t][1][h] for t in T],0) for h in(23,24)};fc=np.median(ac,0);fc=np.array([fc[2],0,-fc[0]])
    for t,a in zip(T,ac):
        w,r=F[t][0],F[t][1];fw=np.array([a[2],0,-a[0]])
        for h,kn,an,he,to in((23,25,27,29,31),(24,26,28,30,32)):
            for i,y,z in((kn,.41,.015),(an,.82,0),(he,.87,-.05),(to,.88,.14)):
                w[i]=w[h]+k*(np.array([0,y,0])+fw*z);d=k*(np.array([0,y,0])+fc*z)*px;r[i]=base[h]+[d[0]/W,d[1]/H,d[2]/W]

def tidy(F,W,H,fps,done=False,use=1.):
    """Clean the tracked joints over the whole clip at once (looks ahead as well as back) and match them to the picture."""
    ok=np.array([f is not None for f in F]);t=np.arange(len(F));T=t[ok]
    g=lambda k,n:np.stack([np.stack([np.interp(t,T,[F[i][k][j][c] for i in T]) for c in range(n)],1) for j in range(33)],1)
    v=np.stack([np.interp(t,T,[F[i][3][j] for i in T]) for j in range(33)],1)
    wo,px=refine(g(0,3),g(1,3)[...,:2]*[W,H],v,fps,**(dict(win=0,tol=0,use=use) if done else {}))
    for i in T:F[i][0][:]=wo[i];F[i][1][:,:2]=px[i]/[W,H]
    return wo

def rot(ax,d):
    d=np.radians(d);c,s=np.cos(d),np.sin(d)
    return np.array({'X':[[1,0,0],[0,c,-s],[0,s,c]],'Y':[[c,0,s],[0,1,0],[-s,0,c]],'Z':[[c,-s,0],[s,c,0],[0,0,1]]}[ax])

def finish(txt,fps,track,size,full=False,aim=None,head=None,room=None,metres=1.7):
    """Clean up the legs and feet; also return joint positions for the viewer."""
    L=txt.splitlines();m=next(i for i,l in enumerate(L) if l.startswith('MOTION'));J=[];st=[]
    for l in L[:m]:
        t=l.split()
        if not t:continue
        if t[0] in('ROOT','JOINT','End'):J.append([t[1],st[-1] if st else -1,None,[]]);cur=len(J)-1
        elif t[0]=='{':st.append(cur)
        elif t[0]=='}':st.pop()
        elif t[0]=='OFFSET':J[st[-1]][2]=np.array(t[1:],float)
        elif t[0]=='CHANNELS':J[st[-1]][3]=t[2:]
    M=np.array([l.split() for l in L[m+3:] if l.strip()],float)
    ht_=None
    if room is not None:   # metres to this skeleton's own units
        b_=space.Body(J,M[:1].copy(),1.);q_=lambda n:b_.P[0,b_.ix[n]];l_=lambda a,b:np.linalg.norm(q_(a)-q_(b));tr=np.linalg.norm((q_('leftUpperArm')+q_('rightUpperArm')-q_('leftUpperLeg')-q_('rightUpperLeg'))/2);ht_=(l_('leftUpperLeg','leftLowerLeg')+l_('leftLowerLeg','leftFoot')+tr)/(1.24*metres/1.7);room=room*ht_
    M,P,info=legs.clean(J,M,fps,track,size,aim,head,room);info.update(J=J,M=M,unit=1/ht_ if ht_ else metres/np.ptp(P[0,:,1]))
    L[m+2]=f'Frame Time: {1/fps:.8f}'
    out='\n'.join(L[:m+3]+[' '.join(f'{v:.5f}' for v in r) for r in M])+'\n'
    view=dict(names=[j[0] for j in J],parents=[j[1] for j in J],height=float(np.ptp(P[0,:,1])),frames=np.round(P[1:],2).tolist())
    return (out,view,info) if full else (out,view)

def quat(R):
    """Rotation matrices to x,y,z,w."""
    m=R.reshape(-1,3,3);t=np.stack([m[:,0,0]-m[:,1,1]-m[:,2,2],m[:,1,1]-m[:,0,0]-m[:,2,2],m[:,2,2]-m[:,0,0]-m[:,1,1],m[:,0,0]+m[:,1,1]+m[:,2,2]],1)
    i=t.argmax(1);q=np.zeros((len(m),4))
    for n in range(4):
        k=i==n
        if not k.any():continue
        a=m[k];s=np.sqrt(np.maximum(1+t[k,n],1e-9))/2;d=4*s
        q[k]=np.stack({0:[s,(a[:,0,1]+a[:,1,0])/d,(a[:,0,2]+a[:,2,0])/d,(a[:,2,1]-a[:,1,2])/d],1:[(a[:,0,1]+a[:,1,0])/d,s,(a[:,1,2]+a[:,2,1])/d,(a[:,0,2]-a[:,2,0])/d],
            2:[(a[:,0,2]+a[:,2,0])/d,(a[:,1,2]+a[:,2,1])/d,s,(a[:,1,0]-a[:,0,1])/d],3:[(a[:,2,1]-a[:,1,2])/d,(a[:,0,2]-a[:,2,0])/d,(a[:,1,0]-a[:,0,1])/d,s]}[n],1)
    return q.reshape(R.shape[:-2]+(4,))

KIDS={11:(13,),12:(14,),13:(15,),14:(16,),23:(25,),24:(26,),25:(27,),26:(28,),15:(17,19,21),16:(18,20,22),27:(29,31),28:(30,32)}
PAR={13:11,14:12,15:13,16:14,25:23,26:24,27:25,28:26}
ENDS={'legs':(25,26,27,28,29,30,31,32),'arms':(13,14,15,16,17,18,19,20,21,22),'body':tuple(range(1,33))}
def by_hand(fix,px,wo,cf,m,fps):
    """What the user corrected, laid over the tracked points. Swaps first, then joints that were dragged. Nothing is written back to the raw tracking."""
    px,wo,cf=px.copy(),wo.copy(),cf.copy();T=len(px)
    for q in fix.get('swaps') or []:
        a,b=max(0,int(q['from'])),min(T,int(q['to'])+1);ix=[choose.SW[j] if j in ENDS[q['part']] else j for j in range(33)]
        for A in(px,wo,cf):A[a:b]=A[a:b][:,ix]
        if q['part']!='body':   # keep each limb hanging from its own hip or shoulder
            for l,r in(((23,24),) if q['part']=='legs' else ((11,12),)):
                for side,o in((l,r),(r,l)):
                    for j in ENDS[q['part']]:
                        if j%2==side%2:px[a:b,j]+=(px[a:b,side]-px[a:b,o])*.5;wo[a:b,j]+=(wo[a:b,side]-wo[a:b,o])*.5
    return pull(fix,px,wo,cf,m,max(2,int(fps*.2)))
def pull(fix,px,wo,cf,m,reach):
    """Move dragged joints to where the user put them; frames close by follow, less and less. Bones keep their length: what the picture shortens goes into depth."""
    T=len(px);pins={}
    for q in fix.get('pins') or []:
        if 0<=int(q['f'])<T:pins.setdefault(int(q['j']),{})[int(q['f'])]=np.array(q['at'],float)
    for j in(11,12,23,24,13,14,25,26,15,16,27,28,0):
        P=pins.get(j)
        if not P:continue
        F=sorted(P);D=np.array([P[f]-px[f,j] for f in F]);t=np.arange(T);d=np.stack([np.interp(t,F,D[:,c]) for c in(0,1)],1)
        far=np.array([min(abs(i-f) for f in F) for i in range(T)]);inside=np.array([any(a<=i<=b and b-a<=reach*4 for a,b in zip(F,F[1:])) for i in range(T)])
        w=np.where(inside,1,np.clip(1-far/(reach+1),0,1));w=w*w*(3-2*w);d*=w[:,None];q=PAR.get(j)
        L=np.linalg.norm(wo[:,j]-wo[:,q],axis=1) if q is not None else None;old=wo[:,j].copy();wo[:,j,:2]+=d*m;px[:,j]+=d
        if q is not None:
            v=wo[:,j]-wo[:,q];flat=np.linalg.norm(v[:,:2],axis=1);z=np.sqrt(np.maximum(L*L-flat**2,0))*np.where(v[:,2]<0,-1,1);k=np.minimum(1,L*1.02/(flat+1e-9));wo[:,j,:2]=wo[:,q,:2]+v[:,:2]*np.where(w>0,k,1)[:,None];wo[:,j,2]=np.where(w>0,wo[:,q,2]+z,wo[:,j,2])
        sh=wo[:,j]-old
        def carry(a):
            for c in KIDS.get(a,()):
                px[:,c]+=d;wo[:,c]+=sh;carry(c)
        if j not in(13,14,25,26):carry(j)   # elbows and knees bend where they are put; hands and feet stay
        cf[:,j]=np.maximum(cf[:,j],w)
    return px,wo,cf
def many(d,W,H,fps):
    """Several looks per frame: pick the path, steady it, and keep the untouched version for comparison."""
    A=lambda c:dict(px=np.array(c['px'],float)[:,:2],world=np.array(c['world'],float),vis=np.array(c['px'],float)[:,2]);L=[[A(c) for c in f] for f in d['looks']]
    if sum(bool(f) for f in L)<4:return None
    px,wo,cf,miss,size=choose.path(L,W,H);raw0=px;fix=d.get('fix') or {}
    mm=np.median(np.linalg.norm((wo[:,11]+wo[:,12]-wo[:,23]-wo[:,24])/2,axis=1))/(size/3.4)
    wo=choose.turning(L,px,wo,cf,size,fps)
    px,wo,cf=choose.nodrop(px.copy(),wo.copy(),cf.copy(),size,fps)
    if fix:px,wo,cf=by_hand(fix,px,wo,cf,mm,fps)
    nx,nw,state=choose.steady(px,wo,cf,size,W,H,fps);keep=np.zeros((len(px),33),bool)
    for q in fix.get('pins') or []:keep[max(0,int(q['f'])-1):int(q['f'])+2,int(q['j'])]=True
    nx,nw,state,_=rigid.connect(nx,nw,cf,size,W,H,fps,px,keep)
    if d.get('outline') and any(m is not None for m in d['outline']):
        nx,nw,_=outline.follow(nx,nw,state,cf,size,W,H,fps,d['outline'],d.get('around') or ());off=(nx[...,0]<0)|(nx[...,0]>W)|(nx[...,1]<0)|(nx[...,1]>H);state=np.where((state>0)&off,2,np.where((state==2)&~off,1,state))
    if fix.get('pins'):   # smoothing must not water down what was set by hand
        nx,nw,_=pull(fix,nx,nw,cf,mm,max(2,int(fps*.1)))
        for q in fix['pins']:
            if 0<=int(q['f'])<len(state):state[int(q['f']),int(q['j'])]=0
    k=np.median(np.linalg.norm((nw[:,11]+nw[:,12]-nw[:,23]-nw[:,24])/2,axis=1));m=size/3.4/max(k,.2);F=[]
    prep=Detector.for_processing()
    for i in range(len(L)):
        raw=np.concatenate([nx[i]/[W,H],nw[i][:,2:]*m/W],1);best=d['hands'][i] if d.get('hands') else {}
        F.append((nw[i].copy(),raw,{n:prep._prep_hand(np.array(best[n],float)/[W,H,W],n,round(i*1000/fps)).tolist() for n in('Left','Right') if best.get(n)},np.where(state[i]==0,np.maximum(cf[i],.5),np.minimum(cf[i]*.5,.25))))
    return F,dict(size=size,steady=nw,world=wo,state=state,raw=raw0,px=nx,miss=miss,conf=cf)

def lying(F,conf,fps):
    """Someone lying down has the floor right under the body: hidden arms and legs cannot hang below it."""
    w=np.array([f[0] for f in F]);v=(w[:,11]+w[:,12]-w[:,23]-w[:,24])/2;a=np.degrees(np.arccos(np.clip(-v[:,1]/(np.linalg.norm(v,axis=1)+1e-9),-1,1)))
    k=legs.smooth(np.clip((a-52)/16,0,1),max(3,int(fps*.2)));low=np.maximum(w[:,[11,12],1].mean(1),w[:,[23,24],1].mean(1))+.09
    for i,f in enumerate(F):
        if k[i]<.01:continue
        for j in range(13,33):
            u=k[i]*np.clip((.6-conf[i,j])/.35,0,1);f[0][j,1]-=u*max(0,f[0][j,1]-low[i]) if j not in(23,24) else 0
def write(L,m,M,fps):
    return "\n".join(L[:m+2]+[f"Frame Time: {1/fps:.8f}"]+[" ".join(f"{v:.5f}" for v in r) for r in M])+"\n"
def solve(text):
    d=json.loads(text);return json.dumps(together(d) if "people" in d else one(d))
def one(d,got_=None,room=None,metres=1.7,raw_=False):
    """text: {w,h,fps,slow,frames:[null|{box:[x0,y0,cw,ch],pose:[[x,y,z,vis]*33],world:[[x,y,z]*33],Left?,Right?}]}"""
    W,H=d['w'],d['h'];fps=d['fps']*d['slow'];prep=Detector.for_processing();F=[]
    M=None
    if 'looks' in d:
        M=got_ or many(d,W,H,fps)
        if M is None:return dict(tracked=0,total=len(d['looks']))
        F,M=M;lying(F,np.where(M['state']==0,np.maximum(M['conf'],.6),np.minimum(M['conf'],.25)),fps)
    for i,f in enumerate(d.get('frames') or []):
        if f is None:F.append(None);continue
        x0,y0,cw,ch=f['box'];ts=round(i*1000/fps);raw=np.array(f['pose'],float);vis=raw[:,3].copy();raw=raw[:,:3]
        def place(q):
            q[:,0]=(q[:,0]*cw+x0)/W;q[:,1]=(q[:,1]*ch+y0)/H;q[:,2]*=cw/W;return q
        raw=place(raw);wo=np.array(f['world'],float)
        F.append((wo,raw,{n:place(prep._prep_hand(np.array(f[n],float),n,ts)).tolist() for n in('Left','Right') if f.get(n)},vis))
    got=sum(f is not None for f in F) if M is None else int((~M['miss']).sum())
    if got<4:return dict(tracked=got,total=len(F))
    no_legs=bool(legs_hidden(F,None if M is None else M['px'],H))
    aim=tidy(F,W,H,fps,M is not None,1. if M is None else M.get('use',1.))
    if no_legs:
        stand(F,W,H,fps);t_=[i for i,f in enumerate(F) if f];aim=np.stack([np.stack([np.interp(np.arange(len(F)),t_,[F[i][0][j,c] for i in t_]) for c in range(3)],1) for j in range(33)],1)
    R=level(F);hd=None
    if M is not None:
        w=M['world'];rx=choose.u(w[:,7]-w[:,8]);rf=choose.u(w[:,0]-(w[:,7]+w[:,8])/2);x,z=choose.face(w,M['conf'],fps);x,z,M['headheld']=rigid.head(x,z,rx,rf,M['steady'],M['state'],fps);hd=[(v@R.T)*[1,-1,-1] for v in(x,z)]
    import mocapy.pipeline as mp_
    mp_._TORSO_EURO_CENTER,mp_._TORSO_EURO_SPINE=((30.,20.,30.),)*2 if M is not None else ((1.,1.5,1.),(1.2,1.5,1.))   # a finished clip is steadied already: the live filter would only make the hips late
    aim=(aim@R.T)*[1,-1,-1];fr=[None if f is None else [dict(zip('xyz',q)) for q in f[0]@R.T] for f in F];px=[None if f is None else [[q[0]*W,q[1]*H,q[2]*W] for q in f[1]] for f in F]
    for f,p in zip(F,px):
        if f is not None:   # head direction: nose and eye corners from the 3D points, steadier side-on than picture depth
            for i in(0,3,6):p[i]=(f[0][i]*400).tolist()
    bvh,view,info=finish(landmarks_to_bvh(fr,px,(W,H),None,frames_hands=[(f[2] or None) if f else None for f in F],mirror=True,stabilize_feet=True,grounding=True),fps,F,(W,H),True,aim,hd,room,metres)
    keep=[i for i,n in enumerate(view['names']) if n!='Site'];q=quat(info['G'][:,keep])
    extra={} if M is None else dict(state=M['state'].tolist(),px=np.round(M['px'],1).tolist(),rawpx=np.round(M['raw'],1).tolist(),conf=np.round(M['conf'],2).tolist(),headheld=[int(v) for v in M.get('headheld',[])])
    R_=dict(**extra,tracked=got,total=len(F),fps=fps,no_legs=no_legs,bvh=bvh,names=view['names'],parents=view['parents'],height=view['height'],rest=np.round(info['rest'],4).tolist(),pos=view['frames'],qn=[view['names'][i] for i in keep],q=np.round(q[1:],5).tolist());return (R_,info) if raw_ else R_
MIND=None
def drawn(w,px,st,sty,fps):
    """The line over the film: an arm nobody can see is drawn where the brain has it, not where the tracker guessed."""
    o=px.copy();m=lambda q:(q[:,11]+q[:,12]-q[:,23]-q[:,24])[:,:2]/2;s=np.linalg.norm(m(px),axis=1)/np.maximum(np.linalg.norm(m(w),axis=1),1e-3);s=space.soft(s,.3*fps)[:,None]
    for i in(0,1):
        h=(space.soft((np.maximum(st[:,13+i],st[:,15+i])>0).astype(float),.1*fps)*sty)[:,None]
        for j in(13+i,15+i,17+i,19+i,21+i):o[:,j]=px[:,j]*(1-h)+(px[:,11+i]+(w[:,j]-w[:,11+i])[:,:2]*s)*h
    return o
def know(w,M,p,d,fps):
    """Let the movement brain settle what a flat film cannot show. Only when this moves like a fighter."""
    global MIND
    if d.get('brain') is False:return w
    if MIND is None:MIND=brain.Brain()
    st=p['state'];cf=M['conf'];seen=np.stack([np.where(np.maximum(st[:,a],st[:,b])>0,.0,np.clip((np.minimum(cf[:,a],cf[:,b])-.3)/.5,.1,1)) for a,b,_ in brain.BONES],1);seen=np.stack([space.soft(seen[:,i],.1*fps) for i in range(8)],1)
    hid=1-np.clip(seen*3,0,1);seen[:,4:]=np.maximum(seen[:,4:],.2)   # a hidden leg was laid along the outline of the body: that still counts for something
    sty=p['style'];g,fit=MIND.think(M['steady'],seen,fps);k=sty*space.soft(np.clip((1.6-fit)/.9,0,1),.2*fps)
    trust=k[:,None]*brain.TRUST;p['fit']=float(np.median(fit));p['knows']=float(k.mean())
    M['world']=brain.straighten(M['world'],g,seen,trust,hid);M['steady']=brain.straighten(M['steady'],g,seen,trust,hid);return brain.straighten(w,g,seen,trust,hid)
def crowd(BD):
    """Per frame: how deep two bodies still overlap, in metres, and where."""
    if len(BD)<2:return []
    I=[space.inside(BD[i],BD[j]) for i in range(len(BD)) for j in range(len(BD)) if i!=j];w=np.stack([x[0] for x in I]);k=w.argmax(0);t=np.arange(w.shape[1]);p=np.stack([x[2] for x in I])[k,t]
    return np.round(np.c_[w[k,t],p],3).tolist()
def together(d):
    """One shot, or many: a film that jumps between cameras is solved shot by shot and laid into one room."""
    if not d.get('cuts'):return shot(d)[0]
    fps=d['fps']*d['slow'];S=[]
    for a,b,q in shots.split(d,d['cuts']):
        try:r,BD,live,cam=shot(q) if b-a>=max(6,.2*fps) else (None,[],[],None)
        except Exception as e:r,BD,live,cam=None,[],[],None   # one unreadable shot must not cost the whole film
        S.append((a,b,r,BD,live,cam))
    return shots.join(d,S,fps,write,quat,brain.read,crowd,d['w'],d['h'])
MIMIC=True
def shot(d):
    """Everybody in one room: same camera, same floor, real distances, hits that land."""
    W,H=d['w'],d['h'];fps=d['fps']*d['slow'];Q=[];sw=[] if d.get('settled') or len(d['people'])<2 else choose.untangle([p['looks'] for p in d['people']],fps)
    for t,a,b in sw:
        A,B=d['people'][a],d['people'][b]
        for k in('looks','hands','outline'):
            if A.get(k) and B.get(k):A[k],B[k]=A[k][:t]+B[k][t:],B[k][:t]+A[k][t:]
    choose.adopt(d['people'],fps)
    if len(d['people'])>1:choose.taken(d['people'],int(fps))
    close=[choose.unsquash(p['looks'],fps,W,H) for p in d['people']]
    for p in d['people']:
        g=many(dict(p,w=W,h=H,around=[o['outline'] for o in d['people'] if o is not p and o.get('outline')]),W,H,fps);Q.append(g)
    live=[i for i,g in enumerate(Q) if g is not None and int((~g[1]['miss']).sum())>=4];out=[dict(tracked=0,total=len(p['looks'])) for p in d['people']]
    if not live:return dict(people=out,swaps=sw),[],[],None
    P=[dict(px=Q[i][1]['px'],Q=Q[i][1]['steady'],state=Q[i][1]['state'],size=Q[i][1]['size']) for i in live];cam=space.room(P,W,H,fps,d.get('fov') or (56. if H>W else 48.),d.get('track'))
    sty=[brain.style(Q[i][1]['steady']) for i in live]
    for p,s in zip(P,sty):p['style']=max(s,.9*max(sty))   # it takes two to fight
    BD=[]
    for i,p in zip(live,P):   # someone at the side of the picture is seen at an angle: turn them back
        F,M=Q[i];w=space.steer(np.array([f[0] for f in F]),p['px'],cam['f'],cam['cx'])
        for k in('world','steady'):M[k]=space.steer(M[k],p['px'],cam['f'],cam['cx'])
        w,M['world'],M['steady']=space.lift([w,M['world'],M['steady']],p,cam,fps)
        # first match the picture, then think: whatever comes after the brain may not lay the raw picture back over its answer
        w,_=refine(w,p['px'],np.where(p['state']==0,np.maximum(M['conf'],.6),np.minimum(M['conf'],.25)),fps,use=1. if cam.get('go') else float(d.get('brain') is not False)*p['style'],win=0,tol=0)
        w=know(w,M,p,d,fps);w,_=choose.honest(w,p['state'],M['conf'],fps,raw=M['raw'],size=M['size']);M['drawn']=drawn(w,p.get('film',p['px']),p['state'],p['style'],fps);M['use']=0. if cam.get('go') else 1. if d.get('brain') is False else 1-p['style']   # a camera that moves: only the film itself has limbs at their true slant, the steadied picture stretches whoever is far off to the side
        F=[(w[t],*f[1:]) for t,f in enumerate(F)]
        if cam.get('go'):   # from what the camera saw to the room that stands still
            tw=lambda A:space.stage.spin(A*[1,1,1],cam['go']['yaw'][:,None]);w=tw(w)
            for k in('world','steady'):M[k]=tw(M[k])
            F=[(w[t],np.c_[p['steadypx'][t]/[W,H],np.asarray(f[1])[:,2:]],*f[2:]) for t,f in enumerate(F)]
        r,info=one(dict(d['people'][i],w=W,h=H,fps=d['fps'],slow=d['slow']),(F,M),p['world'][:,[23,24]].mean(1)[:,[0,2]],p['metres'],True);r['px']=np.round(M['drawn'],1).tolist();out[i]=r;BD.append(space.Body(info['J'],info['M'],info['unit']));BD[-1].plant=info['plant']
    AW=[]
    for b,i in zip(BD,live):   # out of the picture: not enough of the body to go by, or a "body" of quite another size than a moment before
        S=np.asarray(out[i]['state']);C=np.asarray(out[i]['conf']);U=np.asarray(out[i]['px'],float);k=[11,12,13,14,23,24];core=((S[:,k]==0)&(C[:,k]>.45)).sum(1);T=len(S);tr=np.linalg.norm((U[:,11]+U[:,12]-U[:,23]-U[:,24])/2,axis=1);AW.append((np.asarray(Q[i][1]['miss'])[:T]|(core<3),tr))
    if len(BD)==2:   # both are filmed by one camera: when one looks half as big as he should next to the other, it is not him
        r=np.log((AW[0][1]+1)/(AW[1][1]+1));ok=~AW[0][0]&~AW[1][0];r=r-np.median(r[ok] if ok.any() else r)
        for k,(aw,_) in enumerate(AW):n=np.pad(close[live[1-k]],(0,len(aw)))[:len(aw)];aw|=(r*(1 if k else -1)>.5-.2*n)&~AW[1-k][0]
    for k,(b,i) in enumerate(zip(BD,live)):
        g=shots.bridge(b,AW[k][0],fps,BD[1-k] if len(BD)==2 else None)
        for a,z in g:
            for t in range(a,z):out[i]['state'][t]=[2]*33;P[k]['state'][t]=2
    E=space.meet(BD,P,cam,fps)
    if MIMIC:
        L=[[out[i][k] for i in live] for k in('px','state','conf')];match.CLOSE=[close[i] for i in live];cam,_,_=match.frame(BD,*L,cam,fps,W,H);match.aside(BD,*L,cam,fps,W,H);cam,_,_=match.frame(BD,*L,cam,fps,W,H);match.mimic(BD,*L,cam,E,fps)
    strike.land(BD,E,fps,cam);strike.give(BD,E,fps)
    MS=[down.unpack(d['people'][i]['outline'],W,H)[0] if d['people'][i].get('outline') else None for i in live]
    for i,b in enumerate(BD):
        if MS[i]:down.lay(b,MS[i],[m for j,m in enumerate(MS) if j!=i and m],cam,W,H,fps,np.asarray(out[live[i]]['conf'],float))
    for i,b in enumerate(BD):
        o=min((x for j,x in enumerate(BD) if j!=i),key=lambda x:np.linalg.norm((x.at('hips')-b.at('hips'))[:,[0,2]],axis=1).mean(),default=None);k=P[i].get('style',0.);r=brain.read(b,o,[e for e in E if e['sure']!='miss'],i,fps);out[live[i]]['mind']=dict(fighter=round(k,2),knows=round(P[i].get('knows',0.),2),**r)
    for e in E:e['a'],e['b']=live[e['a']],live[e['b']]
    cam,a,z=match.frame(BD,[out[i]['px'] for i in live],[out[i]['state'] for i in live],[out[i]['conf'] for i in live],cam,fps,W,H);cam['misfit']=[round(a,4),round(z,4)]
    for i,b in zip(live,BD):
        r=out[i];keep=[k for k,j in enumerate(b.J) if j[0]!='Site'];L=r['bvh'].splitlines();m=next(k for k,l in enumerate(L) if l.startswith('MOTION'));r['bvh']=write(L,m,b.M,fps);r['pos']=np.round(b.P[1:],3).tolist();r['q']=np.round(quat(b.G[:,keep])[1:],5).tolist();r['metre']=b.u;r['tall']=P[live.index(i)]['metres'];r['steps']=space.steps(b,fps)
        r['px3']=np.round(space.project(cam,np.stack([b.at(b.J[k][0]) for k in keep],1)),1).tolist()
    return dict(people=out,swaps=sw,camera=shots.plain(cam),hits=[{k:v for k,v in e.items()} for e in E],inside=crowd(BD)),BD,live,cam

