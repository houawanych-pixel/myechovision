import cv2,numpy as np,subprocess
from PIL import Image,ImageDraw,ImageFont
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',28);W,H=1080,1370;a=Image.new('RGB',(W,H),(14,18,30));d=ImageDraw.Draw(a)
for x,y,s,c in((16,8,'OLD, laid over the film',(255,150,150)),(556,8,'NOW, laid over the film',(150,255,170)),(16,784,'OLD, from above',(255,150,150)),(556,784,'NOW, from above',(150,255,170))):d.text((x,y),s,font=F,fill=c)
L=np.array(a)[:,:,::-1];c=cv2.VideoCapture('r30.mp4');fr=[];R=((125,160),(675,706),(966,996))
for i in range(996):
    f=c.read()[1];fr.append(cv2.resize(f,(540,960)) if any(p<=i<q for p,q in R) else None)
def over(i,p,n):b=cv2.imread(f'fr/{p}0-{n}-{i:04d}.jpg');m=(np.abs(b.astype(int)-[44,26,20]).sum(2)>95)[...,None];return np.where(m,fr[i]*.35+b*.65,fr[i]).astype(np.uint8)[150:870]
k=[];p=subprocess.Popen(f'ffmpeg -y -loglevel error -f rawvideo -pix_fmt bgr24 -s {W}x{H} -r 30 -i - -c:v libx264 -crf 20 -pix_fmt yuv420p -movflags +faststart /home/claude/Motion_Studio_kicks_outside.mp4'.split(),stdin=subprocess.PIPE)
for s,e in R:
    for rep in(3,6):
        for i in range(s,e):
            o=L.copy();o[50:770,:540]=over(i,'kg','g_wold');o[50:770,540:]=over(i,'kf','g_whole');o[826:1366,:540]=cv2.imread(f'fr/ko0-g_wold-{i:04d}.jpg');o[826:1366,540:]=cv2.imread(f'fr/kn0-g_whole-{i:04d}.jpg')
            for _ in range(rep):p.stdin.write(o.tobytes())
            if rep==3 and i in(140,144,688,691,694,979,982):k.append(cv2.resize(o,(324,411)))
p.stdin.close();p.wait();cv2.imwrite('/tmp/k.jpg',np.hstack(k))
