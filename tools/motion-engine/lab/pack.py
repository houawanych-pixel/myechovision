import zipfile,shutil,os
Z='/home/claude/myechovision/app/motion/engine.zip';N=['engine.py','choose.py','rigid.py','space.py','legs.py','refine.py','outline.py','stage.py','brain.py','down.py','shots.py','match.py','strike.py','fighters.npz'];S='/home/claude/mocap/webpy/';D='/home/claude/myechovision/tools/motion-engine/'
z=zipfile.ZipFile(Z);old={i.filename:z.read(i) for i in z.infolist()}
with zipfile.ZipFile(Z+'.n','w',zipfile.ZIP_DEFLATED) as o:
    old.setdefault('outline.py',b'');old.setdefault('stage.py',b'');old.setdefault('brain.py',b'');old.setdefault('down.py',b'');old.setdefault('shots.py',b'');old.setdefault('match.py',b'');old.setdefault('strike.py',b'');old.setdefault('fighters.npz',b'')
    for k,v in old.items():o.writestr(k,open(S+k,'rb').read() if k in N else v)
os.replace(Z+'.n',Z)
for n in N:shutil.copy(S+n,D+n)
shutil.copy('/home/claude/mocap/onnx/track.py',D+'track_reference.py')
shutil.copy('/home/claude/mocap/onnx/direct.py',D+'pose_reference.py')
