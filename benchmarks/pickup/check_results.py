"""Independent checks on the portable raw tables. No game or tools needed."""
from pathlib import Path
from math import isclose
from statistics import median
from collections import Counter,defaultdict
from decimal import Decimal as D
import sys,csv,json,hashlib,os
os.chdir(Path(__file__).resolve().parent)
prefix=sys.argv[1] if len(sys.argv)>1 else ''
def js(name):return json.loads(Path(name).read_text())
def table(name):
    with open(name,newline='') as f:return list(csv.DictReader(f))
def match(x,y):assert isclose(float(x),float(y),rel_tol=1e-10,abs_tol=1e-10),(x,y)
def idx(r):return r['work'],r['name'],r['abi']
info=js(prefix+'sampling.json')
rounds=info['rounds']
observations=table(info['input'])
groups=defaultdict(list)
places=Counter()
for r in observations:
    if r['ok']=='0':continue
    groups[idx(r)].append(r);places[idx(r),r['position']]+=1
assert len(groups)==80 and len(observations)==info['observations']
assert sum(map(len,groups.values()))==info['accepted']
assert sum(int(r['calls']) for rows in groups.values() for r in rows)==info['calls']
for key,rows in groups.items():
    assert len(set(r['round'] for r in rows))==len(rows)
    assert all(places[key,str(k)]<=rounds//16 for k in range(16))
    if not info['missing']:assert all(places[key,str(k)]==rounds//16 for k in range(16))
for row in table(prefix+'summary.csv'):
    rr=groups[idx(row)]
    assert len(rr)==int(row['samples'])
    for tag,calc in {
        'windows_cycles':lambda r:D(r['thread']),
        'boost_cycles_est':lambda r:D(r['frequency_num'])*10**6*D(r['qpc'])*D(r['thread'])/(D(r['qpf'])*D(r['frequency_den'])*D(r['tsc'])),
        'ns':lambda r:10**9*D(r['qpc'])/D(r['qpf']),
        'core_nj':lambda r:D(r['core_pwh'])*3600/1000,
        'package_nj':lambda r:D(r['package_pwh'])*3600/1000,
    }.items():
        match(row[tag],median([calc(r)/D(r['calls']) for r in rr]))
paths={idx(q):q for q in table(prefix+'dynamic.csv')}
for key,p in paths.items():
    assert sum(int(p[k]) for k in ('body','sound','bridge','entry'))==int(p['total'])
    match(D(p['total'])/D(p['calls']),p['per_call'])
    if key[0]=='routes':
        near=paths['near',*key[1:]]
        miss=paths['miss',*key[1:]]
        assert int(p['total'])==int(near['total'])+(3495009-316)*(int(miss['total'])//205)
for q in table('sizes.csv'):
    assert int(q['game_bytes'])==int(q['body_bytes'])+int(q['entry_adapter_bytes'])+int(q['sound_bridge_bytes'])
    assert int(q['object_bytes'])==int(q['body_bytes'])+int(q['end_padding'])
    who=q['name']
    match(sum(D(i[who]) for i in table('items.csv'))*10,paths['items',who,'game']['total'])
frames=js('pixels.json')
states=js('routes.json')
assert len(frames)==len(states)==9 and frames.keys()==states.keys()
for name in frames:
    assert frames[name]==frames['astra']
    assert sum(r['ticks'] for r in frames[name].values())==32014
    for route,rec in frames[name].items():
        assert {k:v for k,v in rec.items() if k!='frame'}==states[name][route]
assert js('identity.json')['files']['DOOM.exe']=='b3969025f150091e413fc71b49a7397fb8f1572274f7acf1401bc212fb0cc807'
print('Verified all 80 measurement groups, instruction splits, table weights, frame hashes and code-size arithmetic.')
