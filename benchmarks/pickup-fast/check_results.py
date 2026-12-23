"""Independent checks on the portable raw tables. No game or tools needed."""
from pathlib import Path
from math import isclose
from statistics import median
from collections import Counter,defaultdict
from decimal import Decimal as D
import sys,csv,json,hashlib,os
from math import comb
os.chdir(Path(__file__).resolve().parent)
prefix=sys.argv[1] if len(sys.argv)>1 else ''
campaign='holdout_' if prefix in ('holdout_','final40_') else ''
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
slots=defaultdict(list)
for r in observations:
    slots[int(r['round']),r['work'],int(r['position'])].append(r)
    t=D(r['qpc'])/D(r['qpf'])
    duty=D(r['thread'])/D(r['tsc'])
    freq=D(r['frequency_num'])/D(r['frequency_den'])
    sib=1-D(r['sib_idle'])/D(r['sib_wall'])
    ok=D('.97')<=duty<=D('1.005') and sib<D('.12') and 3000<freq<5600
    for meter,maxrate in [('core',6),('package',60)]:
        ok=ok and 0<D(r[meter+'_pwh'])<maxrate*t*10**9
        ok=ok and D('.995')<=D(r[meter+'_100ns'])/(t*10**7)<=D('1.005')
    assert int(r['ok'])==ok
    if r['ok']=='0':continue
    groups[idx(r)].append(r);places[idx(r),r['position']]+=1
methods=len(js(campaign+'variants.json'))+8
assert methods==20 and len(groups)==methods*5 and len(observations)==info['observations']
assert len(slots)==rounds*methods*5
assert sum(x[-1]['ok']=='0' for x in slots.values())==info['missing']
for slot in slots.values():
    assert [int(r['attempt']) for r in slot]==list(range(1,len(slot)+1))
    assert len({(r['name'],r['abi'],r['calls']) for r in slot})==1
    assert all(r['ok']=='0' for r in slot[:-1]) and len(slot)<=5
    assert slot[-1]['ok']=='1' or len(slot)==5
# Check both positions and the immediately preceding method, including
# scheduled cells whose five attempts all failed the quality threshold.
for start in range(0,rounds,methods):
    for w in info['nominal_set_sizes']:
        order=Counter();previous=Counter()
        for rnd in range(start,start+methods):
            method=[]
            for pos in range(methods):
                cell=slots[rnd,w,pos][0]
                method.append((cell['name'],cell['abi']))
                order[method[-1],pos]+=1
            assert len(set(method))==methods
            previous.update(zip(method,method[1:]))
        assert len(order)==methods*methods and set(order.values())=={1}
        assert len(previous)==methods*(methods-1) and set(previous.values())=={1}
assert sum(map(len,groups.values()))==info['accepted']
assert sum(int(r['calls']) for rows in groups.values() for r in rows)==info['calls']
for key,rows in groups.items():
    assert len(set(r['round'] for r in rows))==len(rows)
    assert all(places[key,str(k)]<=rounds//methods for k in range(methods))
    if not info['missing']:assert all(places[key,str(k)]==rounds//methods for k in range(methods))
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
assert len(table(prefix+'summary.csv'))==len(groups)
def ratios(rows,key):
    results={}
    for r in rows:
        cycles=D(r['thread'])
        time=D(r['qpc'])/D(r['qpf'])
        value={'windows_cycles':cycles,'core_nj':D(r['core_pwh'])*D('3.6'),
              'package_nj':D(r['package_pwh'])*D('3.6'),'ns':time*10**9,
              'boost_cycles_est':time*cycles*D(r['frequency_num'])*10**6/(D(r['tsc'])*D(r['frequency_den']))}
        results[r['round']]=value[key]/D(r['calls'])
    return results
for p in table(prefix+'paired.csv'):
    x=ratios(groups[idx(p)],p['metric'])
    y=ratios(groups[p['work'],p['baseline'],'game'],p['metric'])
    values=sorted((x[k]/y[k]-1)*100 for k in x.keys()&y.keys())
    n=len(values)
    assert n==int(p['pairs'])
    k=max(j for j in range(n//2) if 40*sum(comb(n,z) for z in range(j+1))<=2**n)
    match(median(values),p['median_percent'])
    match(values[k],p['lower_percent'])
    match(values[-1-k],p['upper_percent'])
    assert sum(z<0 for z in values)==int(p['faster_or_lower'])
paths={idx(q):q for q in table(prefix+'dynamic.csv')}
for key,p in paths.items():
    assert sum(int(p[k]) for k in ('body','sound','bridge','entry'))==int(p['total'])
    match(D(p['total'])/D(p['calls']),p['per_call'])
    if key[0]=='routes':
        near=paths['near',*key[1:]]
        miss=paths['miss',*key[1:]]
        assert int(p['total'])==int(near['total'])+(3495009-316)*(int(miss['total'])//205)
for q in table(campaign+'sizes.csv'):
    assert int(q['game_bytes'])==int(q['body_bytes'])+int(q['entry_adapter_bytes'])+int(q['sound_bridge_bytes'])
    assert int(q['object_bytes'])==int(q['body_bytes'])+int(q['end_padding'])
    who=q['name']
    match(sum(D(i[who]) for i in table(campaign+'items.csv'))*10,paths['items',who,'game']['total'])
frames=js('pixels.json')
states=js('routes.json')
assert len(frames)==len(states)==13 and frames.keys()==states.keys()
for name in frames:
    assert frames[name]==frames['astra']
    assert sum(r['ticks'] for r in frames[name].values())==32014
    for route,rec in frames[name].items():
        assert {k:v for k,v in rec.items() if k!='frame'}==states[name][route]
assert js('identity.json')['files']['DOOM.exe']=='b3969025f150091e413fc71b49a7397fb8f1572274f7acf1401bc212fb0cc807'
if campaign:
    assert js('holdout_pixels.json')=={'balanced':frames['astra']}
    identity=js('holdout_identity.json')
    for k,v in js('identity.json')['shared_kernel_digests'].items():
        if k!='aligned':assert identity['shared_kernel_digests'][k]==v
    for k in ('DOOM.exe','commands.dat'):
        assert identity['files'][k]==js('identity.json')['files'][k]
    assert 'All seven general-purpose register sentinels survived' in Path('holdout_validation.log').read_text()
    full=prefix=='final40_'
    assert rounds==(40 if full else 20) and info['input']==('final40.csv' if full else 'holdout.csv')
    sel=lambda x:[(q['round'],q['position'],q['work'],q['name'].replace('aligned','balanced'),q['abi']) for q in x if q['attempt']=='1']
    assert sel(observations)==sel(table('confirmed.csv' if full else 'repeat.csv'))
    if full:assert table('final40_dynamic.csv')==table('holdout_dynamic.csv')
import manual
game=js('standalone.json')
audit=js('game_audit.json')
test=manual.candidates('holdout' if campaign else 'final')
for n,(va,fields,code) in test.items():
    assert hashlib.sha256(code).hexdigest()==js(campaign+'identity.json')['shared_kernel_digests'][n]
    assert len(code)<=422 and len(set(fields))==8
    src='fast' if n=='aligned' else n
    entry,offset,b=manual.candidates('standalone')[src]
    g=game[src];call=g['relative_sound_call']
    assert hashlib.sha256(b).hexdigest()==g['pickup_sha256']
    assert len(code)==len(b)==g['pickup_bytes']==422-g['padding']
    assert fields==offset and code[:call+1]==b[:call+1] and code[call+5:]==b[call+5:]
    for start,raw in ((va,code),(entry,b)):
        assert start+call+5+int.from_bytes(raw[call+1:call+5],'little',signed=True)==0x4031f5
    assert audit[src]['code_bytes']==g['machine_code_bytes']==15680-g['padding']
    assert audit[src]['code_fixups']==564 and audit[src]['external_callers']==1
    assert ('Passed on '+g['file']) in Path('standalone-'+src+'.log').read_text()
for w in ('routes','miss','near','taken','items'):
    if not campaign:assert paths[w,'fast','game']['total']==paths[w,'aligned','game']['total']
    assert int(paths[w,'fast','game']['total'])-int(paths[w,'nine','game']['total'])==int(paths[w,'fast','game']['calls'])
print('Verified all 100 measurement groups, instruction splits, table weights, frame hashes and code-size arithmetic.')
