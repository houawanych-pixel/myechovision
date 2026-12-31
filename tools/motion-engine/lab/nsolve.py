import sys,json,time;sys.path[:0]=['../webpy'];import engine
def load(n,H,fps=24):
    d=json.load(open(f'../rigs/shot2/{n}.json'));return dict(w=576,h=H,fps=fps,slow=1,cuts=d['cuts'] or [],track=d['track'],people=[dict(looks=l,outline=o) for l,o in zip(d['looks'],d['outline'])])
if __name__=='__main__':
    n,H=sys.argv[1],int(sys.argv[2]);t=time.time();R=json.loads(engine.solve(json.dumps(load(n,H))));json.dump(R,open(f'g_{n}.json','w'));print(round(time.time()-t),'s',R['camera'].keys() if R.get('camera') else None)
