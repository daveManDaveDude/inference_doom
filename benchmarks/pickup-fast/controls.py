# SPDX-License-Identifier: GPL-2.0-or-later
"""Recreate, collect and analyse the additional two-factor experiment."""
import csv,hashlib,json,os,shutil,struct,subprocess,sys
from pathlib import Path
from collections import Counter,defaultdict
from statistics import median
from analyse import interval,read,write
import manual
root=Path(__file__).resolve().parent
work=root.parent/'pickup-register-test'
added='eager_jump eager_return defer_jump defer_return store counted both fast_count'.split()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def metadata():
    assert work.resolve().parent==root.parent and work!=root
    return json.loads((work/'variants.json').read_text())
def prepare():
    assert work.parent==root.parent
    if work.exists():
        assert (work/'.original-experiment').read_text()==str(root)
        assert not (work/'mechanism.csv').exists() and not (work/'collect.csv').exists(), 'Keep the measured controls. Use another checkout for a fresh build.'
    else:
        work.mkdir()
        (work/'.original-experiment').write_text(str(root))
    assert metadata_path()==work
    for f in ('build.py manual.py mechanism.hex xy.hex xy-nine.hex body.hex finish.hex '
              'collect-front.hex collect-end.hex counted.hex '
              'bench.c mechanism.c sample.h meter.h pickup.c common.h cases.h layout.h game.S '
              'validate.c registers.S trace.c step.S audit.py calls.dat '
              'capture.c routes.py identity.py commands.dat').split():
        shutil.copyfile(root/f,work/f)
    def execute(args,log=None):
        p=subprocess.run(args,cwd=work,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        print(p.stdout,flush=True)
        p.check_returncode()
        if log:(work/log).write_text(p.stdout)
    py=[sys.executable,'-B']
    execute([*py,'build.py','prep-mechanism','capture','validate','trace','bench'])
    specs=metadata()
    src=Path('../DOOM.exe').read_bytes()
    assert hashlib.sha256(src).hexdigest()==json.loads(Path('identity.json').read_text())['files']['DOOM.exe']
    code=manual.candidates('mechanism')
    assert code['fast']==manual.candidates('final')['fast']
    for n,(va,fields,b) in code.items():
        assert specs[n]['va']==va and specs[n]['fixups']==fields
        if not n.startswith(('eager_','defer_')):continue
        assert len(b)==422 and b[46:343]==src[0x1701:0x182a] and b[348:]==src[0x182f:0x1879]
        assert b[343]==0xe8 and struct.unpack_from('<i',b,344)[0]+va+348==0x4031f5
    execute([str(work/'validate.exe')],'validation.log')
    execute([str(work/'trace.exe')],'trace.log')
    execute([*py,'audit.py'],'audit.log')
    execute([*py,'identity.py'])
    data=dict(bench_sha256=sha(work/'bench.exe'),source_sha256=sha(work/'mechanism.hex'),
              original_sha256=hashlib.sha256(src).hexdigest(),calls_sha256=sha(work/'calls.dat'),
              bodies={n:hashlib.sha256(b).hexdigest() for n,(va,r,b) in code.items()})
    (work/'mechanism.json').write_text(json.dumps(data,indent=2)+'\n')
    print('Driver ready in',work)
def metadata_path():
    assert not work.is_symlink() and work.resolve().parent==root.parent
    return work.resolve()
def render():
    assert metadata_path()==work
    files=json.loads((work/'identity.json').read_text())['files']
    assert sha(work/'capture.exe')==files['capture.exe']
    subprocess.run([sys.executable,'-B','routes.py','--pixels',*added],cwd=work,check=True)
    reference=json.loads(Path('pixels.json').read_text())['astra']
    pixels=json.loads((work/'trial.json').read_text())
    assert set(pixels)==set(added) and all(a==reference for a in pixels.values())
    shutil.copyfile(work/'trial.json',root/'mechanism_pixels.json')
def collect():
    assert metadata_path()==work
    m=json.loads((work/'mechanism.json').read_text())
    assert sha(work/'bench.exe')==m['bench_sha256']
    assert sha(root/'mechanism.hex')==m['source_sha256']
    assert sha(root/'calls.dat')==m['calls_sha256']
    for name in ('mechanism.json','mechanism.csv','collect.csv','sizes.csv','instructions.csv','validation.log','trace.log','audit.log','identity.json'):
        dst=name if name.startswith('mechanism.') or name=='collect.csv' else 'mechanism_'+name
        shutil.copyfile(work/name,root/dst)
    analyse()
def analyse():
    experiment(False)
    experiment(True)
def experiment(collecting):
    stem='collect' if collecting else 'mechanism'
    records=read(stem+'.csv')
    names=('esi_sz esi_sp fast nine store counted both fast_count' if collecting else
           'astra esi_sp fast eager_jump eager_return defer_jump defer_return blank').split()
    works={'routes':3495009,'miss':205}
    if collecting:works.update(near=316,taken=157,items=250)
    code=json.loads(Path('mechanism.json').read_text())
    assert code['source_sha256']==sha(Path('mechanism.hex'))
    assert code['bodies']['fast']==json.loads(Path('identity.json').read_text())['shared_kernel_digests']['fast']
    control_id=json.loads(Path('mechanism_identity.json').read_text())
    assert all(control_id['shared_kernel_digests'][k]==v for k,v in code['bodies'].items())
    assert control_id['files']['bench.exe']==code['bench_sha256']
    if Path('mechanism_pixels.json').exists():
        frames=json.loads(Path('mechanism_pixels.json').read_text())
        assert set(frames)==set(added)
        assert all(v==json.loads(Path('pixels.json').read_text())['astra'] for v in frames.values())
    sizes={r['name']:r for r in read('mechanism_sizes.csv')}
    trace=read('mechanism_instructions.csv')
    expected={'astra':13,'esi_sp':10,'fast':10,'eager_jump':13,'eager_return':13,'defer_jump':10,'defer_return':10}
    expected.update(esi_sz=10,nine=9,store=9,counted=9,both=9,fast_count=10)
    for n,count in expected.items():
        assert int(sizes[n]['miss_game'])==count
        sample=[int(t['instructions']) for t in trace if t['name']==n and t['group']=='far']
        assert sample==[count]*160
        if n.startswith(('eager_','defer_')):
            assert int(sizes[n]['body_bytes'])==422 and int(sizes[n]['body_fixups'])==9
    assert 'All seven general-purpose register sentinels survived' in Path('mechanism_validation.log').read_text()
    accepted=defaultdict(dict)
    schedule=Counter()
    fields=['windows_cycles','ns','core_nj','package_nj']
    for r in records:
        def num(key):return int(r[key])
        n=r['name'];w=r['work'];j=num('round')
        assert n in names and w in works and 0<=j<24 and r['abi']=='game'
        assert num('calls')%works[w]==0
        if num('attempt')==1:schedule[w,n,num('position')]+=1
        sec=num('qpc')/num('qpf')
        valid=.97<=num('thread')/num('tsc')<=1.005 and 3000<num('frequency_num')/num('frequency_den')<5600 and 1-num('sib_idle')/num('sib_wall')<.12
        for meter,limit in [('core',6e9),('package',60e9)]:
            valid=valid and 0<num(meter+'_pwh')<sec*limit and sec*.995e7<=num(meter+'_100ns')<=sec*1.005e7
        assert int(valid)==num('ok')
        if not valid:continue
        assert j not in accepted[w,n]
        accepted[w,n][j]=dict(zip(fields,[v/num('calls') for v in (num('thread'),sec*1e9,3.6*num('core_pwh'),3.6*num('package_pwh'))]))
    assert len(schedule)==64*len(works) and set(schedule.values())=={3}
    means=[];paired=[]
    for w in works:
        for n in names:
            x=accepted[w,n]
            means.append(dict(work=w,name=n,samples=len(x),miss_instructions=expected.get(n,1),
                              **{k:median(row[k] for row in x.values()) for k in fields}))
        contrasts=[('eager_jump','astra'),('defer_jump','eager_jump'),
                           ('defer_return','eager_return'),('eager_return','eager_jump'),
                           ('defer_return','defer_jump'),('fast','defer_return'),('fast','esi_sp')]
        if collecting:
            contrasts=[(n,base) for n in names[2:] for base in ('esi_sp','esi_sz','fast','nine') if n!=base]
            contrasts += [('both','store'),('both','counted')]
        for n,baseline in contrasts:
            x=accepted[w,n];y=accepted[w,baseline];common=x.keys()&y.keys()
            for k in fields:
                mid,lo,hi,cov=interval([100*(x[j][k]/y[j][k]-1) for j in common])
                paired.append(dict(work=w,name=n,baseline=baseline,metric=k,pairs=len(common),median_percent=mid,
                                   lower_percent=lo,upper_percent=hi,coverage=cov))
    write(stem+'_summary.csv',means)
    write(stem+'_paired.csv',paired)
    print('Compared all four combinations, with',sum(len(x) for x in accepted.values()),'accepted windows.')
if __name__=='__main__':
    assert len(sys.argv)==2
    {'prepare':prepare,'collect':collect,'analyse':analyse,'render':render}[sys.argv[1]]()
