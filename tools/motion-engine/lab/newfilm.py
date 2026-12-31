import cv2,numpy as np,subprocess
from PIL import Image,ImageDraw,ImageFont
F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s);W,H=1080,1500
def pipe(o,fps):return subprocess.Popen(f'ffmpeg -y -loglevel error -f rawvideo -pix_fmt bgr24 -s {W}x{H} -r {fps} -i - -c:v libx264 -crf 20 -r 30 -pix_fmt yuv420p -movflags +faststart {o}'.split(),stdin=subprocess.PIPE)
def lab(L):
    a=Image.new('RGB',(W,H),(14,18,30));d=ImageDraw.Draw(a)
    for x,y,s,q,c in L:d.text((x,y),s,font=F(q),fill=c)
    return np.array(a)[:,:,::-1].copy()
def frames(f,a,b):
    c=cv2.VideoCapture(f);o={};i=0
    while i<b:
        ok,m=c.read()
        if not ok:break
        if i>=a:o[i]=m
        i+=1
    return o
def over(a,b):m=(np.abs(b.astype(int)-[44,26,20]).sum(2)>95)[...,None];return np.where(m,a*.45+b*.55,a).astype(np.uint8)
w=(255,255,255);y=(255,216,74);r=(255,120,120);g=(120,240,150)
# 1 punches he never threw, and the flying kick: film, before, now
p=pipe('/home/claude/Motion_Studio_no_fake_punches.mp4',30);keep=[]
for a,b,t,s in((582,602,'Her leg was read as his arm: he "punched"',5),(500,520,'Her knee was read as his arm',5),(280,300,'Right after a cut: arm shot out',5),(886,916,'Flying kick: she stayed on the floor',4)):
    G=frames('r30.mp4',a,b);B=lab([(20,14,t,34,y),(20,70,'Your film',28,w),(560,70,'3D over the film, now',28,w),(20,985,'BEFORE',30,r),(560,985,'NOW',30,g)])
    for i in range(a,b):
        n=cv2.imread(f'fr/m0-g_whole-{i:04d}.jpg');q=cv2.imread(f'fr/m0-g_wprev-{i:04d}.jpg');f=cv2.resize(G[i],(540,960));o=B.copy();o[112:972,:540]=f[50:910];o[112:972,540:]=over(f,n)[50:910];o[1030:1500,:540]=q[180:650];o[1030:1500,540:]=n[180:650]
        for _ in range(s):p.stdin.write(o.tobytes())
        if i in(592,512,287,902):keep.append(cv2.resize(o,(432,600)))
p.stdin.close();p.wait()
# 2 the new clip
p=pipe('/home/claude/Motion_Studio_new_clip.mp4',24)
for n,cl,a,b,off,h,t in(('g_nA','nA',0,73,0,634,'Shot 1: wide'),('g_nU','nT',105,129,105,634,'Later shot: both found again'),('g_nC','nC',0,120,0,960,'The man in white')):
    G=frames(f'../rigs/{cl}.mp4',a,b)
    for sl in((1,2) if n!='g_nC' else (1,)):
        B=lab([(20,14,t+('  (half speed)' if sl==2 else ''),34,y),(20,70,'Your clip',28,w),(560,70,'3D over the clip',28,w)]+([(20,770,'3D, same camera',28,w)] if h==634 else [(16,1090,'3D, same camera',24,w)]))
        for i in range(a,b):
            m=cv2.imread(f'fr/m0-{n}-{i-off:04d}.jpg');f=cv2.resize(G[i],(540,h));o=B.copy()
            if h==634:o[112:746,:540]=f;o[112:746,540:]=over(f,m);z=cv2.resize(m,(586,688));o[812:1500,247:833]=z
            else:o[112:1072,:540]=f;o[112:1072,540:]=over(f,m);z=cv2.resize(m,(225,400));o[1086:1486,428:653]=z
            for _ in range(sl):p.stdin.write(o.tobytes())
            if sl==1 and (n,i) in(('g_nA',10),('g_nA',50),('g_nU',115),('g_nC',30),('g_nC',70),('g_nC',86)):keep.append(cv2.resize(o,(432,600)))
p.stdin.close();p.wait();cv2.imwrite('/tmp/k.jpg',np.vstack([np.hstack(keep[:5]),np.hstack(keep[5:10])]))
