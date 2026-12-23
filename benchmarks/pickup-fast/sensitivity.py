# SPDX-License-Identifier: GPL-2.0-or-later
"""Repeatability checks within complete 20-round rotations, using raw windows."""
from analyse import read,write,interval,works,metrics
from statistics import median
from math import isclose
from collections import defaultdict
def sample(r):
    def val(col):return int(r[col])
    elapsed=val('qpc')/val('qpf')
    duty=val('thread')/val('tsc')
    freq=val('frequency_num')/val('frequency_den')
    active=1-val('sib_idle')/val('sib_wall')
    n=val('calls')
    return dict(quiet=duty>=.99 and active<.05,frequency=freq,
                windows_cycles=val('thread')/n,ns=elapsed*1e9/n,core_nj=3.6*val('core_pwh')/n,
                package_nj=3.6*val('package_pwh')/n,boost_cycles_est=elapsed*duty*freq*1e6/n)
def compare(stem,n):
    used=defaultdict(dict)
    for r in read(stem+'.csv'):
        if r['abi']!='game' or r['ok']!='1':continue
        target=used[r['work'],r['name']]
        j=int(r['round'])
        assert 0<=j<n and j not in target
        target[j]=sample(r)
    obj={(r['work'],r['baseline'],r['metric']):r for r in read(stem+'_paired.csv')
          if r['name']=='balanced' and r['abi']=='game'}
    groups=[('full',set(range(n)))]
    if n==40:groups.extend([('first',set(range(20))),('second',set(range(20,40)))])
    for w in works:
        a=used[w,'balanced']
        for other in ('esi_sp','esi_sz','astra','fast','nine'):
            b=used[w,other]
            common=a.keys()&b.keys()
            for rotation,which in groups:
                for subset in ['all','quiet','quiet_and_matched']:
                    keep=common&which
                    if subset!='all':keep={j for j in keep if a[j]['quiet'] and b[j]['quiet']}
                    if subset=='quiet_and_matched':
                        keep={j for j in keep if max(a[j]['frequency'],b[j]['frequency'])<=1.01*min(a[j]['frequency'],b[j]['frequency'])}
                    for k in metrics:
                        changes=[100*(a[j][k]/b[j][k]-1) for j in sorted(keep)]
                        if len(changes)>=6:
                            mid,lo,hi,cov=interval(changes)
                        else:
                            mid=median(changes) if changes else ''
                            lo=hi=cov=''
                        if rotation=='full' and subset=='all':
                            q=obj[w,other,k]
                            assert len(changes)==int(q['pairs'])
                            for x,y in zip((mid,lo,hi),('median','lower','upper')):
                                assert isclose(x,float(q[y+'_percent']),abs_tol=1e-9)
                        yield dict(dataset=stem,rotation=rotation,subset=subset,work=w,baseline=other,
                                   metric=k,pairs=len(changes),lower=sum(v<0 for v in changes),
                                   median_percent=mid,lower_percent=lo,upper_percent=hi,coverage=cov)
if __name__=='__main__':
    rows=[*compare('holdout',20),*compare('final40',40)]
    write('sensitivity.csv',rows)
    print('Rechecked',len(rows),'comparisons from the raw measurements, including quiet paired windows.')
