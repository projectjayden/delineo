"""Predeclared extension of cap_dmp_study. Required DMP only; never edits engine.
Primary: fixed admission, cap20 vs matched uniform, day21, seeds201:300.
Secondary: day42, daily admission lottery, cap40/60, half/double hall ventilation.
Lottery ranks existing attendees by a fixed per-day permutation, shared across
policies and epidemic seeds. It never creates a visit absent in baseline.
"""
import sys,json,csv,gzip,hashlib,subprocess,concurrent.futures
from pathlib import Path
import numpy as np
import cap_dmp_study as old
ROOT=old.ROOT; DATA=ROOT/'data/local/cap-deep'; RUNS=ROOT/'runs/cap-deep'; OUT=ROOT/'results/cap-deep'
DAYS=42

def save(p,x):
 p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(x,indent=2))
def read(p):return json.loads(p.read_text())
def specs():
 out=[]
 for arm in ['baseline','cap20','uniform20','lottery_cap20','lottery_uniform20']:
  out.append(dict(arm=arm,seed_start=201,n=100,q=9))
 for c in [40,60]:
  for a in ['cap','uniform']:out.append(dict(arm=f'{a}{c}',seed_start=201,n=20,q=9))
 for q in [4.5,18]:
  for a in ['baseline','cap20','uniform20']:out.append(dict(arm=f'{a}_q{q}',seed_start=201,n=20,q=q))
 return out

def profile(arm):
 a=arm.split('_q')[0].replace('lottery_','')
 if a=='baseline':return old.BASE_ATTEND
 c=int(''.join(x for x in a if x.isdigit())); cap=[min(n,int(c*.4)) for n in old.BASE_ATTEND]
 return cap if a.startswith('cap') else old.largest_remainder(old.BASE_ATTEND,sum(cap))

def patterns(arm,days=42):
 counts=profile(arm); out={}
 rng=np.random.default_rng(20261117)
 ranks=[rng.permutation(40).tolist() for d in range(days)]
 for h in range(days*24):
  hod=h%24; frame={'homes':{},'places':{}}; present={}
  if 8<=hod<18:
   j=hod-8; eligible=list(range(old.BASE_ATTEND[j])); keep=counts[j]
   if 'lottery' in arm:eligible=sorted(eligible,key=lambda i:ranks[h//24].index(i))
   for start,place in [(0,'2001'),(40,'2002')]:
    for i in eligible[:keep]:present[str(start+i)]=place
  for i in range(80):
   p=str(i)
   if p in present:frame['places'].setdefault(present[p],[]).append(p)
   else:frame['homes'].setdefault(str(i//4),[]).append(p)
  assert sum(map(len,frame['homes'].values()))+sum(map(len,frame['places'].values()))==80
  out[str((h+1)*60)]=frame
 return out

def prepare():
 for s in specs():
  d=DATA/s['arm']; save(d/'pap.json',old.build_pap()); save(d/'patterns.json',patterns(s['arm']))
  save(d/'provenance.json',dict(synthetic=True,days=42,profile=profile(s['arm']),lottery='Daily fixed rank; eligible baseline attendees only; same across seeds'))
 save(OUT/'protocol.json',dict(days=42,specs=specs(),primary='fixed cap20 vs uniform20 day21, 100 NEW seeds201-300',bootstrap=20000,lottery_seed=20261117,limitations=['Invented attendance','Fixed home Q150','DMP database is not clinical validation','Intervals describe Monte Carlo noise only','Seed pairing does not preserve draw alignment after paths diverge']))
 save(OUT/'delta-machine.json',old.delta_edges())

def run(job):
 arm,seed,q,zero,days,name=job; dest=RUNS/name
 if (dest/'manifest.json').exists() and read(dest/'manifest.json')['status']=='complete':return name
 if dest.exists():raise RuntimeError(f'Incomplete output {dest}')
 cfg=old.base_config(seed,zero);cfg.update(length=days*1440,ventilation_coeff=q)
 cp=RUNS/'configs'/f'{name}.json';save(cp,cfg)
 data=DATA/arm
 if days==21:data=old.DATA/('uniform' if arm=='uniform20' else arm)
 cmd=[sys.executable,str(old.RUNNER),'run','--engine',str(old.ENGINE),'--data',str(data),'--config',str(cp),'--output',str(dest),'--max-memory-mb','768','--timeout-seconds','600']
 r=subprocess.run(cmd,capture_output=True,text=True)
 if r.returncode:raise RuntimeError(name+' '+r.stdout[-1000:]+r.stderr[-2000:])
 return name

def execute():
 jobs=[(s['arm'],k,s['q'],False,42,f"{s['arm']}-{k}") for s in specs() for k in range(s['seed_start'],s['seed_start']+s['n'])]
 jobs += [('baseline',0,9,True,42,'zero'),('baseline',101,9,False,21,'replay101-21'),('baseline',101,9,False,42,'replay101-42'),('baseline',201,9,False,42,'repeat201')]
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
  for i,name in enumerate(ex.map(run,jobs),1):
   if i%20==0 or i==len(jobs):print(i,'/',len(jobs),name,flush=True)

def analyze():
 import pandas as pd
 rows=[]; daily=[]; events=[]; indexes=[]; audit=[]
 for s in specs():
  for seed in range(s['seed_start'],s['seed_start']+s['n']):
   arm=s['arm']; f=RUNS/f'{arm}-{seed}'; m=read(f/'manifest.json'); meta=read(f/'result.json')['metadata']; sources=meta['timeline_source_counts']
   assert m['status']=='complete' and meta['dmp_mode']=='required' and sources.get('fallback',0)==0
   states=pd.read_csv(f/'states.csv'); states['day']=states.time_minutes/1440
   with gzip.open(f/'simdata.json.gz','rt') as z: snaps=json.load(z)
   last={}; first={}; idxshed={}; idxstop={}
   for minute,b in sorted(snaps.items(),key=lambda x:int(x[0])):
    b=next(iter(b.values())); t=int(minute)
    for p,flag in b.items():
     if p not in first:first[p]=t
     if p in ['0','40'] and int(flag)&2 and not int(flag)&(8|16|32):idxshed.setdefault(p,t)
     if p in idxshed and int(flag)&(8|16|32):idxstop.setdefault(p,t)
    last=b
   incidence=read(f/'incidence.json'); poi=pd.read_csv(f/'poi-incidence.csv'); pc=dict(zip(poi.place_id.astype(str),poi.attributed_infections))
   assert len(first)==sources['dmp'] and len(first)-2==incidence['home']+sum(pc.values())
   counts={day:sum(t<=day*1440 for t in first.values())-2 for day in [14,21,28,35,42]}
   for day in [14,21,28,35,42]:
    ids=[p for p,t in first.items() if t<=day*1440 and p not in ['0','40']]
    r=states[states.time_minutes==day*1440].iloc[0]
    rows.append(dict(arm=arm,seed=seed,day=day,secondary=counts[day],small_group=sum(int(p)<40 for p in ids),large_group=sum(int(p)>=40 for p in ids),infectious=int(r.Infectious),latent=int(r.Infected),home42=incidence['home'],small_hall42=pc.get('2001',0),large_hall42=pc.get('2002',0),q=s['q']))
   for r in states[states.time_minutes%1440==0].itertuples():daily.append(dict(arm=arm,seed=seed,day=r.day,secondary=r.ever_infected-2,infectious=r.Infectious,hospitalized=r.Hospitalized))
   for p,t in first.items():events.append(dict(arm=arm,seed=seed,person=int(p),infection_day=t/1440,index=p in ['0','40']))
   for p,t in idxshed.items():indexes.append(dict(arm=arm,seed=seed,person=p,first_shedding_day=t/1440,stop_shedding_day=idxstop.get(p,0)/1440))
   audit.append(dict(arm=arm,seed=seed,dmp=sources['dmp'],fallback=sources.get('fallback',0),seconds=m['elapsed_seconds'],db=m['dmp_db_sha256'],engine=m['engine_git']['commit']))
 for name,data in [('runs',rows),('daily',daily),('infections',events),('index-timelines',indexes),('audit',audit)]:pd.DataFrame(data).to_csv(OUT/f'{name}.csv',index=False)
 # regression controls, same inputs and seed must agree exactly
 def frame(n):return pd.read_csv(RUNS/n/'states.csv')
 original=pd.read_csv(old.RUNS/'baseline-101/states.csv')
 assert original.equals(frame('replay101-21'))
 assert frame('replay101-42').iloc[:len(original)].reset_index(drop=True).equals(original)
 assert frame('baseline-201').equals(frame('repeat201'))
 assert frame('zero').ever_infected.max()==0
 save(OUT/'validation.json',dict(completed=len(audit)+4,ensemble_runs=len(audit),zero_control=True,old_replay_exact=True,horizon_prefix_exact=True,repeat_exact=True,fallback_total=sum(a['fallback'] for a in audit),unique_database_hashes=list(set(a['db'] for a in audit)),unique_engine_commits=list(set(a['engine'] for a in audit))))
 print('Validated',len(audit)+4,'runs',flush=True)

if __name__=='__main__':globals()[sys.argv[1]]()
