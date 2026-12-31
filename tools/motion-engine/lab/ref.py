"""Strikes in the Muay Thai clip written down by looking at the plain film (no skeleton, no engine). a 0 red, 1 blue.
(scene, first frame, last frame, who, kind, where it lands)"""
import sys,json
REF=[('1',34,46,0,'hand','head/arm'),('1',48,62,0,'hand','head/arm'),('1',64,80,0,'leg','body'),('1',140,160,0,'leg','body'),('1',214,232,0,'leg','body'),
('3',22,30,0,'hand','arm'),('3',68,76,0,'hand','head/arm'),('3',74,82,0,'leg','body'),('3',94,101,1,'leg','body'),('3',129,135,0,'leg','body'),
('4',0,4,0,'leg','head/arm'),('4',27,33,0,'hand','arm'),('4',38,45,0,'leg','body'),('4',95,99,0,'leg','leg'),('4',116,124,1,'hand','arm'),('4',176,183,0,'hand','arm'),('4',183,189,1,'hand','head/arm'),('4',197,204,0,'leg','body'),
('5',22,30,0,'leg','head/arm'),('5',52,62,0,'hand','head/arm'),('5',78,83,1,'hand','arm'),('5',88,93,1,'hand','arm'),('5',98,103,0,'hand','arm'),('5',102,108,0,'leg','body/leg'),('5',117,124,1,'hand','head/arm'),('5',156,163,0,'hand','head/arm'),('5',169,182,0,'leg','body')]
def region(p):return 'head/arm' if p=='head' or 'arm' in p else 'body' if p in('chest','belly') else 'leg'
def go(pre,quiet=True):
    o={}
    for kind in('leg','hand'):
        tp=fn=fp=place=0;err=[];miss=[];extra=[]
        for n in'1345':
            H=[h for h in json.load(open(f'{pre}{n}.json'))['hits'] if h['ok'] and (('hand' not in h['limb'])==(kind=='leg'))];used=set()
            for q in REF:
                if q[0]!=n or q[4]!=kind:continue
                c=[k for k,h in enumerate(H) if h['a']==q[3] and q[1]-3<=h.get('t3',h['t'])<=q[2]+3]
                if c:
                    tp+=1;used|=set(c);h=H[c[0]];place+=any(region(H[k]['part']) in q[5] or q[5] in region(H[k]['part']) or q[5]=='arm' and region(H[k]['part'])=='head/arm' for k in c)
                else:fn+=1;miss.append(f'{n}:{q[1]}')
            for k,h in enumerate(H):
                if k not in used:fp+=1;extra.append(f"{n}:{h['t']} {h['a']} {h['limb']}")
        o[kind]=(f'found {tp}/{tp+fn}, right area {place}/{tp}, not on my list {fp}',miss,extra)
    return o
if __name__=='__main__':
    for pre in sys.argv[1:]:
        for k,v in go(pre).items():print(pre,k,*v)
