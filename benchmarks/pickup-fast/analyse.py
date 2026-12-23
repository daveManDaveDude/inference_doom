"""Recompute every table from the raw meter windows and native traces.
Standard library only. The paired intervals are exact binomial order limits.
"""
from pathlib import Path
from statistics import median
from math import comb
from collections import defaultdict,Counter
import csv,json,os,sys
os.chdir(Path(__file__).resolve().parent)

def read(path):
    with open(path,newline='') as f:return list(csv.DictReader(f))
def write(name,rows):
    with open(name,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def interval(x):
    # x[k]..x[n-k-1] covers a continuous population median with probability
    # 1 - 2 * P[Binom(n, 1/2) <= k]. Choose the narrowest interval >= 95%.
    x=sorted(x);n=len(x)
    assert n>=6
    k=0
    while 2*sum(comb(n,i) for i in range(k+2))<=0.05*(2**n):k+=1
    prob=1-2*sum(comb(n,i) for i in range(k+1))/(2**n)
    return median(x),x[k],x[n-k-1],prob
def percentile(x,p):
    x=sorted(x);idx=(len(x)-1)*p
    return x[int(idx)]+(x[min(len(x)-1,int(idx)+1)]-x[int(idx)])*(idx-int(idx))

works={'routes':3495009,'miss':205,'near':316,'taken':157,'items':250}
far=works['routes']-works['near']
metrics=['windows_cycles','boost_cycles_est','ns','core_nj','package_nj']
campaign='holdout_' if len(sys.argv)>1 and sys.argv[1] in ('holdout.csv','holdout','final40.csv') else ''
sizes={x['name']:{k:int(v) for k,v in x.items() if k!='name'} for x in read(campaign+'sizes.csv')}
traces=read(campaign+'instructions.csv')
def path_counts(name,abi,w):
    if name=='blank':return dict(total=works[w],entry=0,bridge=0,sound=0)
    def total(group,key):
        if group=='taken':
            return sum(int(r[key]) for r in subset['near'] if r['taken']=='1')
        if group=='far':
            assert len({r[key] for r in subset[group]})==1
            return int(subset[group][0][key])
        return sum(int(r[key]) for r in subset[group])
    subset=defaultdict(list)
    for r in traces:
        if r['name']==name:subset[r['group']].append(r)
    assert len(subset['near'])==316 and len(subset['items'])==250 and len(subset['far'])==160
    assert total('near','taken')==157 and total('items','taken')==250 and total('far','taken')==0
    assert total('far','instructions')==sizes[name]['miss_game']
    def select(key):
        if w=='routes':return total('far',key)*far+total('near',key)
        if w=='miss':return total('far',key)*works[w]
        return total(w,key)
    n=select('instructions');a=select('entry_adapter')
    if abi=='direct':n-=a;a=0
    return dict(total=n,entry=a,bridge=select('sound_bridge'),sound=select('sound'))

def summarise(input_file,stem='',partial=False):
    rows=read(input_file)
    rounds=max(int(r['round']) for r in rows)+1
    if partial:rounds-=1
    filtered=[r for r in rows if int(r['round'])<rounds]
    data=defaultdict(dict)
    used=[]
    positions=Counter()
    accepted=0
    for r in filtered:
        if r['ok']!='1':continue
        rnd=int(r['round'])
        w=r['work'];name=r['name'];abi=r['abi'];key=(w,name,abi)
        assert rnd not in data[key]
        positions[(*key,int(r['position']))]+=1
        def i(k):return int(r[k])
        n=i('calls');assert n%works[w]==0
        elapsed=i('qpc')/i('qpf')
        freq=i('frequency_num')/i('frequency_den')
        active=i('thread')/i('tsc')
        sib=1-i('sib_idle')/i('sib_wall')
        assert .97<=active<=1.005 and sib<.12 and 3000<freq<5600
        assert abs(i('core_100ns')*1e-7/elapsed-1)<=.005 and abs(i('package_100ns')*1e-7/elapsed-1)<=.005
        assert abs(float(r['mhz'])-freq)<.0001
        observation=dict(windows_cycles=i('thread')/n,boost_cycles_est=elapsed*active*freq*1e6/n,
                         ns=elapsed*1e9/n,core_nj=i('core_pwh')*3.6/n,package_nj=i('package_pwh')*3.6/n,
                         mhz=freq,duty=active,sibling=max(0,sib),seconds=elapsed,
                         tsc_mhz=i('tsc')/elapsed/1e6,core_w=i('core_pwh')*3.6e-9/elapsed,
                         package_w=i('package_pwh')*3.6e-9/elapsed,calls=n)
        data[key][rnd]=observation
        used.append(observation);accepted+=1
    aggregated=[];paired=[];dynamic=[]
    for w in works:
        configs=[(j,k) for (i,j,k) in data if i==w]
        if not configs:continue
        baseline=data[w,'astra','game']
        blank=data[w,'blank','game']
        methods=len(configs)
        if not partial:
            assert rounds%methods==0
        for n,a in sorted(configs,key=lambda c:(c[1]!='game',list(sizes).index(c[0]) if c[0] in sizes else 99)):
            m=data[w,n,a]
            if not partial:
                for p in range(methods):assert positions[w,n,a,p]<=rounds//methods
            idx=dict(work=w,name=n,abi=a)
            path=path_counts(n,a,w)
            dyn=dict(**idx,calls=works[w],**path,body=path['total']-path['entry']-path['bridge']-path['sound'],per_call=path['total']/works[w])
            dynamic.append(dyn)
            row=dict(**idx,samples=len(m),instructions=dyn['per_call'],calls=sum(y['calls'] for y in m.values()))
            for key in metrics:
                x=[y[key] for y in m.values()]
                row[key]=median(x)
                row[key+'_p25']=percentile(x,.25)
                row[key+'_p75']=percentile(x,.75)
                # Incremental cost over a RET-only control. CPU overlap means
                # this is not a stand-alone latency or an isolated joule count.
                row[key+'_vs_empty']=median(m[r][key]-blank[r][key] for r in m.keys()&blank.keys())
                for control in (['astra','esi_sp','esi_sz','clang_sp','fast']+(['nine'] if campaign else [])):
                    baseline=data.get((w,control,'game'))
                    if not baseline:continue
                    common=m.keys()&baseline.keys()
                    diff=[(m[r][key]/baseline[r][key]-1)*100 for r in common]
                    if len(diff)<6 and partial:continue
                    mid,lo,hi,cov=interval(diff)
                    paired.append(dict(**idx,baseline=control,metric=key,pairs=len(common),
                            faster_or_lower=sum(x<0 for x in diff),median_percent=mid,
                            lower_percent=lo,upper_percent=hi,coverage=cov))
            aggregated.append(row)
    info=dict(input=input_file,rounds=rounds,observations=len(filtered),accepted=accepted,
            rejected=len(filtered)-accepted,missing=rounds*len(data)-accepted,
            calls=sum(r['calls'] for r in used),runtime_s=sum(r['seconds'] for r in used),
            nominal_set_sizes=works)
    for field in ['mhz','duty','sibling','seconds','tsc_mhz','core_w','package_w']:
        x=[y[field] for y in used]
        info[field]=[min(x),percentile(x,.25),median(x),percentile(x,.75),max(x)]
    print(json.dumps(info,indent=1))
    print('Workload, implementation, ABI, dynamic instructions, Windows cycles, estimated core clocks, ns, core nJ, package nJ')
    for r in aggregated:
        if r['abi']=='game' and r['name'] in ['astra','esi_sz','esi_sp','clang_sp','blank',*list(sizes)[9:]]:
            print(r['work'],r['name'],r['abi'],*[round(r[k],3) for k in ['instructions',*metrics]])
    if not partial:
        write(stem+'summary.csv',aggregated);write(stem+'paired.csv',paired);write(stem+'dynamic.csv',dynamic)
        Path(stem+'sampling.json').write_text(json.dumps(info,indent=2)+'\n')
    return aggregated,paired,info
if __name__=='__main__':
    args=[s for s in sys.argv[1:] if not s.startswith('--')]
    summarise(*(args or ['confirmed.csv']),partial='--partial' in sys.argv)
