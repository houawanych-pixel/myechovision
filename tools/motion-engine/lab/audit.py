"""Every stage scored on its own against fights whose true 3D is known. Nothing here uses the engine's own hit finder as the judge.
usage: audit.py clips...   env G=file prefix (g_ by default)"""
import sys,json,os,numpy as np;sys.path[:0]=['../webpy'];import space
from rigid import soft,runs
YAW=dict(diff=5.5,same=5.5,ang=45,deep=-70,twin=45,miss=8)
rot=lambda v,y:np.stack([v[...,0]*np.cos(np.radians(y))-v[...,2]*np.sin(np.radians(y)),v[...,1],v[...,0]*np.sin(np.radians(y))+v[...,2]*np.cos(np.radians(y))],-1)
IX={'leftUpperArm':11,'rightUpperArm':12,'leftLowerArm':13,'rightLowerArm':14,'leftHand':15,'rightHand':16,'leftUpperLeg':23,'rightUpperLeg':24,'leftLowerLeg':25,'rightLowerLeg':26,'leftFoot':27,'rightFoot':28}
BN=[(s+a,s+b) for s in('left','right') for a,b in(('UpperArm','LowerArm'),('LowerArm','Hand'),('UpperLeg','LowerLeg'),('LowerLeg','Foot'))]
# strikes written down from the script of the fight: who, kind, seconds it starts and ends
PLAN=[(0,'jab',.8,1.7),(0,'cross',1.7,2.7),(0,'roundhouse kick',2.7,4.1),(1,'cross',4.5,5.4),(1,'front kick',5.4,6.5),(0,'side kick',8.2,9.4),(0,'hook',9.4,10.6)]
U=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
an=lambda a,b:np.degrees(np.arccos(np.clip((U(a)*U(b)).sum(-1),-1,1)))
class Truth:
    def __init__(s,n):
        g=json.load(open(n+'.json'));s.j={k:np.array([[p[k] for p in f] for f in g]) for k in g[0][0]};s.uv={k:v[...,:2]*[960,720] for k,v in s.j.items()};s.X={k:rot(v[...,2:],YAW[n]) for k,v in s.j.items()};s.T=len(g)
    def hip(s,i):return (s.X['leftUpperLeg'][:,i]+s.X['rightUpperLeg'][:,i])/2
    def surf(s,p,i,r):
        """Distance from points p to the surface of true body i, and which part."""
        X=s.X;sh=(X['leftUpperArm'][:,i]+X['rightUpperArm'][:,i])/2;hp=s.hip(i);C=[('head',X['head'][:,i]+[0,.05,0],X['head'][:,i]+[0,.06,0],.105),('body',sh,hp,.14)]+[(('arm' if 'Arm' in a else 'leg'),X[a][:,i],X[b][:,i],{'UpperArm':.05,'LowerArm':.042,'UpperLeg':.08,'LowerLeg':.055}[a.replace('left','').replace('right','')]) for a,b in BN]
        D=np.stack([np.linalg.norm(space.near(p,a,b)-p,axis=1)-w-r for _,a,b,w in C]);return D.min(0),[C[k][0] for k in D.argmin(0)]
    def strikes(s):
        o=[]
        for i,kind,a,b in PLAN:
            a,b=int(a*30),min(s.T,int(b*30));best=None
            for sd in('left','right'):
                k=sd+('Foot' if 'kick' in kind else 'Hand');v=s.X[k][:,i]-s.hip(i);w=s.hip(1-i)-s.hip(i);r=(v*U(w*[1,0,1])).sum(1)[a:b];q=r.max()-r[0]
                if best is None or q>best[0]:best=(q,k,a+int(r.argmax()))
            _,k,t=best;d,part=s.surf(s.X[k][:,i],1-i,.06 if 'Foot' in k else .055);lo,hi=max(0,t-5),min(s.T,t+6);m=lo+int(d[lo:hi].argmin());o.append(dict(who=i,kind=kind,limb=k,peak=t,t=m,gap=float(d[m]),touch=bool(d[m]<.05),part=part[m]))
        return o
def score(n,pre='g_',quiet=False):
    S=Truth(n);R=json.load(open(f'{pre}{n}.json'));P=R['people'];T=min(S.T,len(P[0]['pos']));out={}
    px=[np.array(p['px'])[:T] for p in P];hp=[(q[:,23]+q[:,24])/2 for q in px];th=[(S.uv['leftUpperLeg'][:T,i]+S.uv['rightUpperLeg'][:T,i])/2 for i in(0,1)]
    own=(np.linalg.norm(hp[0]-th[0],axis=1)+np.linalg.norm(hp[1]-th[1],axis=1))/2;sw=(np.linalg.norm(hp[0]-th[1],axis=1)+np.linalg.norm(hp[1]-th[0],axis=1))/2;bad=sw<own-6;out['swapped frames']=int(bad.sum());ok=~bad&(np.linalg.norm(th[0]-th[1],axis=1)>1)
    H=np.ptp(S.uv['head'][:T,:,1]-S.uv['leftFoot'][:T,:,1]) ;H=np.median(np.maximum(S.uv['leftFoot'][:T,:,1],S.uv['rightFoot'][:T,:,1])-S.uv['head'][:T,:,1])*1.12
    e2=np.stack([np.linalg.norm(px[i][:,IX[k]]-S.uv[k][:T,i],axis=1) for i in(0,1) for k in IX],1);out['2D joint error % height']=round(float(np.median(e2[ok])/H*100),1)
    lr=[]
    for i in(0,1):
        for a,b in(('leftFoot','rightFoot'),('leftHand','rightHand')):
            x=np.linalg.norm(px[i][:,IX[a]]-S.uv[a][:T,i],axis=1)+np.linalg.norm(px[i][:,IX[b]]-S.uv[b][:T,i],axis=1);y=np.linalg.norm(px[i][:,IX[a]]-S.uv[b][:T,i],axis=1)+np.linalg.norm(px[i][:,IX[b]]-S.uv[a][:T,i],axis=1);lr.append((y<x-.06*H)&ok)
    out['left/right mixed % frames']=round(float(np.mean(lr))*100,1)
    at=lambda i,k:np.array(P[i]['pos'],float)[:T,P[i]['names'].index(k)]*P[i]['metre']
    ld=[an(at(i,b)-at(i,a),S.X[b][:T,i]-S.X[a][:T,i])[ok] for i in(0,1) for a,b in BN];out['limb direction deg']=round(float(np.mean(ld)),1);out['legs only']=round(float(np.mean([ld[q] for q in(2,3,6,7,10,11,14,15)])),1)
    f2=[1,0,1];face=lambda l,r:np.cross((l-r)*f2,[0,1,0]);yw=[an(face(at(i,'leftUpperLeg'),at(i,'rightUpperLeg')),face(S.X['leftUpperLeg'][:T,i],S.X['rightUpperLeg'][:T,i]))[ok] for i in(0,1)];ys=[an(face(at(i,'leftUpperArm'),at(i,'rightUpperArm')),face(S.X['leftUpperArm'][:T,i],S.X['rightUpperArm'][:T,i]))[ok] for i in(0,1)];out['hips facing deg']=round(float(np.mean(yw)),1);out['chest facing deg']=round(float(np.mean(ys)),1)
    hh=lambda i:(at(i,'leftUpperLeg')+at(i,'rightUpperLeg'))/2;e=(hh(1)-hh(0))-(S.hip(1)-S.hip(0))[:T];out['left-right spacing m']=round(float(np.abs(e[ok,0]).mean()),2);out['depth spacing m']=round(float(np.abs(e[ok,2]).mean()),2);out['depth spacing incl swaps']=round(float(np.abs(e[:,2]).mean()),2)
    # strikes, judged by the script
    ST=S.strikes();det=[h for h in R['hits'] if h['ok'] and h.get('sure','confirmed')!='uncertain'];L={'left hand':'leftHand','right hand':'rightHand','left foot':'leftFoot','right foot':'rightFoot','left knee':'leftLowerLeg','right knee':'rightLowerLeg'};used=set();rows=[];dirs=[];ext=[];place=[];tim=[]
    for s in ST:
        i,k,t=s['who'],s['limb'],min(s['peak'],T-2)
        if bad[t]:rows.append((s,None,'people swapped here'));continue
        a=max(0,t-6);v=lambda X,H_:(X[t]-H_[t])-(X[a]-H_[a]);d=an(v(at(i,k),hh(i)),v(S.X[k][:,i],S.hip(i)));dirs.append(float(d));z_=slice(max(0,t-2),t+3);top=k.replace('Foot','UpperLeg').replace('Hand','UpperArm');lim=float(an(at(i,k)[z_]-at(i,top)[z_],(S.X[k][:,i]-S.X[top][:,i])[z_]).mean());ext.append(lim);c=[(abs(h.get('t3',h['t'])-s['t']),q) for q,h in enumerate(det) if h['a']==i and L[h['limb']].replace('LowerLeg','Foot')==k and abs(h.get('t3',h['t'])-s['t'])<=8];h=min(c)[1] if c else None
        rel=np.linalg.norm((at(i,k)[s['t']]-hh(1-i)[s['t']])-(S.X[k][s['t'],i]-S.hip(1-i)[s['t']])) if s['t']<T else np.nan;place.append(rel)
        if h is not None:used.add(h);tim.append(abs(det[h].get('t3',det[h]['t'])-s['t']))
        rows.append((s,det[h] if h is not None else None,f'limb points {lim:.0f} deg off, path {d:.0f} deg off, striking point off {rel*100:.0f} cm'))
    fine=[q for q,h in enumerate(det) if q not in used];extra=0
    for q in fine:   # anything else it called a hit: was there really something touching?
        h=det[q];k=L[h['limb']];t=h.get('t3',h['t']);d,_=S.surf(S.X[k][:,h['a']],1-h['a'],.06);
        if bad[min(t,T-1)] or d[max(0,t-4):t+5].min()>.08:extra+=1
    tp=sum(r[1] is not None and r[0]['touch'] for r in rows);fp=sum(r[1] is not None and not r[0]['touch'] for r in rows)+extra;fn=sum(r[1] is None and r[0]['touch'] for r in rows);out.update({'striking limb points off deg':round(np.mean(ext),0) if ext else None,'strike direction deg':round(np.mean(dirs),0) if dirs else None,'striking point off cm':round(np.nanmean(place)*100) if place else None,'hits right/false/missed':(tp,fp,fn),'timing frames':round(np.mean(tim),1) if tim else None})
    if not quiet:
        print('==',n,out)
        for s,h,x in rows:print(f"   {s['kind']:16s} true gap {s['gap']*100:4.0f} cm {'TOUCH' if s['touch'] else 'miss '} at {s['t']} on {s['part']:4s} | engine: {(h['part']+' at '+str(h.get('t3',h['t']))+' '+h.get('sure','')) if h else '-':28s} {x}")
    return out
if __name__=='__main__':
    for n in sys.argv[1:]:score(n,os.environ.get('G','g_'))
