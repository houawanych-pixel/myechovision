import cv2,json,numpy as np,subprocess
from PIL import Image,ImageDraw,ImageFont
F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s);W,H=1080,1420;OUT='/home/claude/Motion_Studio_same_camera_shot.mp4'
R=json.load(open('g_whole.json'));S=R['camera']['shots'];c=cv2.VideoCapture('r30.mp4');keep=[]
p=subprocess.Popen(f'ffmpeg -y -loglevel error -f rawvideo -pix_fmt bgr24 -s {W}x{H} -r 30 -i - -c:v libx264 -crf 21 -pix_fmt yuv420p -movflags +faststart {OUT}'.split(),stdin=subprocess.PIPE)
def lab(k):
    a=Image.new('RGB',(W,H),(14,18,30));d=ImageDraw.Draw(a);y=(255,216,74);w=(255,255,255)
    for x,yy,s,q,col in((16,8,'Your film',28,w),(556,8,'3D, same camera shot',28,w),(16,1014,f'Camera {k+1} of 3 in the room',22,y),(556,1014,'3D laid over the film',22,y)):d.text((x,yy),s,font=F(q),fill=col)
    return np.array(a)[:,:,::-1].copy()
L=[lab(k) for k in range(3)]
for i in range(1100):
    f=c.read()[1];k=max(j for j,s in enumerate(S) if i>=s['t0']);o=L[k].copy();a=cv2.resize(f,(540,960));b=cv2.imread(f'fr/m0-g_whole-{i:04d}.jpg');o[50:1010,:540]=a;o[50:1010,540:]=b;o[1044:1420,:540]=cv2.imread(f'fr/s0-g_whole-{i:04d}.jpg')[12:388]
    m=(np.abs(b.astype(int)-[44,26,20]).sum(2)>95)[...,None];z=np.where(m,a*.45+b*.55,a).astype(np.uint8);o[1044:1420,540:]=z[190:566];p.stdin.write(o.tobytes())
    if i in(200,392,402,412,825,833,849,1000):keep.append(cv2.resize(o,(432,568)))
p.stdin.close();p.wait();cv2.imwrite('/tmp/k.jpg',np.vstack([np.hstack(keep[:4]),np.hstack(keep[4:])]))
