import sys,json,os,subprocess,numpy as np;sys.path[:0]=['../webpy'];import runall,engine,brain
def go(n,pre,on=True,mind=None):
    d=runall.payload(n);
    if os.path.exists(f'st{n}.json'):d['track']=json.load(open(f'st{n}.json'))
    if not on:d['brain']=False
    engine.MIND=mind or (brain.Brain(f'br_{n}.npz') if os.path.exists(f'br_{n}.npz') else brain.Brain());R=json.loads(engine.solve(json.dumps(d)));json.dump(R,open(f'{pre}{n}.json','w'));return R
if __name__=='__main__':
    for n in('bxa','bxb','bxk'):go(n,'b0_',False);go(n,'b1_')
