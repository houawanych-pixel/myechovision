import base64,os,sys,json,pickle,time,numpy as np;sys.path[:0]=['../webpy'];import engine,sol2,space
def payload(n):
    W,H=(720,1280) if n in'12345' else (960,720);return dict(w=W,h=H,fps=30,slow=1,people=[dict(looks=sol2.looks(l),**({'outline':[None if x is None else base64.b64encode(x.tobytes()).decode() for x in m]} if m and not os.environ.get('NOOUT') else {})) for l,m in zip(pickle.load(open(f'lk{n}.pkl','rb')),(pickle.load(open(f'lkm{n}.pkl','rb')) if os.path.exists(f'lkm{n}.pkl') else [None]*4))])
def run(n):
    t=time.time();d=payload(n);d.update({'track':json.load(open(f'st{n}.json'))} if os.path.exists(f'st{n}.json') and not os.environ.get('NOTRACK') else {});R=json.loads(engine.solve(json.dumps(d)));json.dump(R,open(f'g_{n}.json','w'));print(n,round(time.time()-t),'s','tilt',round(np.degrees(R['camera']['tilt'])),'high',round(R['camera']['h'],2),'sizes',np.round(R['camera']['scale'],2),'deepest overlap cm',max([x[0] for x in R['inside']] or [0])*100)
    for e in R['hits']:print('   ',f"{e['t']:4d} {'red blue'.split()[e['a']]:4s} {e['limb']:10s} on {e['part']:13s} speed {e['speed']:.1f} | gap {e['gap0']*100:.0f} cm -> {e.get('gap',9)*100:.0f} cm",'' if e['ok'] else 'NOT FORCED')
    return R
if __name__=='__main__':
    for n in sys.argv[1:]:run(n)
