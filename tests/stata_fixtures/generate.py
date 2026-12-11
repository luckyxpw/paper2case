"""Known-truth DGPs, fixed seed 20261107; no real researcher data is used."""

import argparse
import csv
import io
import json
import math
import random
from collections import defaultdict
from pathlib import Path
from urllib.request import urlopen

SEED = 20261107


def write_csv(path, rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    text = stream.getvalue()
    if not path.exists() or path.read_bytes() != text.encode("utf-8"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="")


def residual(values, *covariates):
    result = [x-sum(values)/len(values) for x in values]
    orthogonal = []
    for covariate in covariates:
        vector = [x-sum(covariate)/len(covariate) for x in covariate]
        for basis in orthogonal:
            scale = sum(x*y for x,y in zip(vector,basis))
            vector = [x-scale*y for x,y in zip(vector,basis)]
        norm = math.sqrt(sum(x*x for x in vector))
        if norm > 1e-12:
            orthogonal.append([x/norm for x in vector])
    for basis in orthogonal:
        scale = sum(x*y for x,y in zip(result,basis))
        result = [x-scale*y for x,y in zip(result,basis)]
    return result


def did_data(*, violated=False, few=False):
    rng = random.Random(SEED+int(violated)+2*int(few))
    n = 30 if few else 240
    groups = [4]*(12 if few else 100)+[10]*(12 if few else 120)+[0]*(6 if few else 20)
    unit_fe = [rng.gauss(0,1) for _ in range(n)]
    noises = {(unit,t):rng.gauss(0,.2) for unit in range(n) for t in range(1,15)}
    means = defaultdict(list)
    for (unit,t),value in noises.items():
        means[groups[unit],t].append(value)
    means = {key:sum(values)/len(values) for key,values in means.items()}
    rows=[]
    for unit,g in enumerate(groups):
        for t in range(1,15):
            treated = int(g>0 and t>=g)
            tau = (.2 if violated else 2 if few else 1+1.5*(t-g)) if treated else 0
            violation = .5*(t-g+1) if violated and g>0 and t<g else 0
            y = unit_fe[unit]+.1*t+noises[unit,t]-means[g,t]+tau+violation
            rows.append({'unit':unit+1,'time':t,'first_treat':g,'treat':treated,'y':y,'true_tau':tau})
    truth = sum(row['true_tau'] for row in rows if row['treat'])/sum(row['treat'] for row in rows)
    return rows, {'att':truth,'pretrend_violated':violated,'units':n}


def iv_data(*, weak=False, exclusion=False, direct_effect=.10):
    rng = random.Random(SEED+10+int(weak)+2*int(exclusion))
    n = 400 if exclusion else 2000
    z = [rng.gauss(0,1) for _ in range(n)]
    u = residual([rng.gauss(0,1) for _ in range(n)],z)
    v = residual([rng.gauss(0,1) for _ in range(n)],z)
    epsilon = residual([rng.gauss(0,.5) for _ in range(n)],z)
    x0 = residual([rng.gauss(0,1) for _ in range(n)],z)
    beta, pi, gamma = (0 if exclusion else 1.5), (.003 if weak else 1), (direct_effect if exclusion else 0)
    rows=[]
    for i in range(n):
        d = pi*z[i]+.6*u[i]+v[i]
        y = beta*d+u[i]+gamma*z[i]+(0 if exclusion else epsilon[i])
        rows.append({'unit':i+1,'cluster':i+1 if exclusion else i//20+1,'z':z[i],'d':d,'y':y,'x0':x0[i],'x_bad':z[i]+x0[i]})
    return rows, {'beta':beta,'first_stage':pi,'direct_effect':gamma,'exclusion_violated':exclusion}


def ssiv_data():
    rng = random.Random(SEED+20)
    n,k=300,30
    shocks=[{'shock':j+1,'g':rng.gauss(0,1)} for j in range(k)]
    shares=[]
    totals=[]
    exposure=[]
    for i in range(n):
        raw=[rng.gammavariate(.25,1) for _ in range(k)]
        total=rng.uniform(.65,.98)
        weights=[x/sum(raw)*total for x in raw]
        totals.append(total)
        exposure.append(sum(weight*shock['g'] for weight,shock in zip(weights,shocks)))
        shares.extend({'unit':i+1,'shock':j+1,'share':weight} for j,weight in enumerate(weights))
    u=residual([rng.gauss(0,.05) for _ in range(n)],totals,exposure)
    v=[rng.gauss(0,.1) for _ in range(n)]
    x0=residual([rng.gauss(0,1) for _ in range(n)],totals,exposure)
    pre1=residual([rng.gauss(0,.1) for _ in range(n)],totals,exposure)
    pre2=residual([rng.gauss(0,.1) for _ in range(n)],totals,exposure)
    rows=[]; panel=[]
    for i in range(n):
        d=.8*exposure[i]+u[i]+v[i]
        y=1.8*d+2*totals[i]+u[i]
        item={'unit':i+1,'time':3,'cluster':i+1,'y':y,'d':d,'z':exposure[i],'x0':x0[i]}
        rows.append(item)
        panel += [item | {'time':1,'y':pre1[i]},item | {'time':2,'y':.2+pre2[i]},item]
    average=[sum(s['share'] for s in shares if s['shock']==j+1)/n for j in range(k)]
    eff=sum(average)**2/sum(weight**2 for weight in average)
    return rows,panel,shares,shocks,{'beta':1.8,'eff_n_shocks':eff,'n_shocks':k}


def generate(directory: Path, *, limit=None, dry_run=False, download_real=True):
    datasets={};truth={}
    for name,kwargs in [('did_clean',{}),('did_pretrend',{'violated':True}),('did_few',{'few':True})]:
        datasets[name],truth[name]=did_data(**kwargs)
    datasets['did_unbalanced']=datasets['did_clean'][1:]
    truth['did_unbalanced']={'unbalanced':True}
    for name,kwargs in [('iv_strong',{}),('iv_weak',{'weak':True}),('iv_exclusion',{'exclusion':True}),
                        ('iv_exclusion_robust',{'exclusion':True,'direct_effect':.6})]:
        datasets[name],truth[name]=iv_data(**kwargs)
    balance_rng=random.Random(SEED+40)
    datasets['iv_balance_joint']=[item | {'x_bad':item['z']+balance_rng.gauss(0,1)} for item in datasets['iv_strong']]
    truth['iv_balance_joint']={'balance_violated':True,'n_variables':2}
    regional,panel,shares,shocks,ss_truth=ssiv_data()
    datasets.update({'ssiv':regional,'ssiv_panel':panel,'shares':shares,'shocks':shocks})
    truth['ssiv']=ss_truth
    datasets['ssiv_balance_joint']=[item | {'x_bad':item['z']+balance_rng.gauss(0,.1)} for item in regional]
    truth['ssiv_balance_joint']={'balance_violated':True,'n_variables':2}
    selected=list(datasets)[:limit]
    if dry_run:
        return {'datasets':selected,'seed':SEED}
    directory.mkdir(parents=True,exist_ok=True)
    for name in selected:
        write_csv(directory/(name+'.csv'),datasets[name])
    if download_real:
        path=directory/'mpdta.dta'
        if not path.exists():
            with urlopen('https://raw.githubusercontent.com/friosavila/playingwithstata/master/drdid/mpdta.dta',timeout=30) as response:
                path.write_bytes(response.read())
    (directory/'truth.json').write_text(json.dumps(truth,indent=2)+'\n',encoding='utf-8')
    return {'datasets':selected,'seed':SEED,'truth':truth}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=Path('cache/stata/fixtures'))
    parser.add_argument('--limit',type=int)
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    if args.limit is not None and args.limit<0:
        parser.error('--limit must be nonnegative')
    print(json.dumps(generate(args.output,limit=args.limit,dry_run=args.dry_run),indent=2))
