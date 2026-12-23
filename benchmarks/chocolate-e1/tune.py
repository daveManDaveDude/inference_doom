# SPDX-License-Identifier: GPL-2.0-or-later
"""Small-code compiler trials on exactly the same E1 sources and assets."""
from pathlib import Path
import json,subprocess,struct,hashlib,sys,time,os
os.chdir(Path(__file__).resolve().parent)
root=Path('output')
baseopt='-Oz -flto -fno-asynchronous-unwind-tables -fno-unwind-tables -fomit-frame-pointer -mpreferred-stack-boundary=2 -mincoming-stack-boundary=2 -flto-partition=one -mtune=pentiumpro'
def trial(name,opts,mode='--geometry --tight',quick=True):
    path=root/name
    path.mkdir(exist_ok=True,parents=True)
    with (path/'build.log').open('wb') as f:
        r=subprocess.run([sys.executable,'-u','make_e1.py','--name',name,'--opt',opts]+mode.split(),stdout=f,stderr=-2)
        if r.returncode:
            print(name,'build failed',flush=True)
            return
    exe=path/'chocolate-e1.exe'
    raw=exe.read_bytes()
    n=struct.unpack_from('<I',raw,raw.index(b'.text\0')+8)[0]
    p=subprocess.run([exe,'-selftest'],cwd='.',timeout=12)
    if p.returncode:print(name,'selftest failed',p.returncode,flush=True);return
    if quick:
        with (path/'run.log').open('wb') as log:
            r=subprocess.run([sys.executable,'tests/journeys.py',exe,'--no-pixels','--reference','tests/routes.json'],stdout=log,stderr=-2)
        if r.returncode:print(name,'journey mismatch',flush=True);return
    sizes=dict(name=name,options=opts,mode=mode,text=n,exe=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    (path/'size.json').write_text(json.dumps(sizes,indent=2)+'\n')
    print(name,n,len(raw),opts[len(baseopt):],flush=True)
    return sizes
def explore():
    samples=[]
    def add(flags):
        row=trial('tune%02d'%len(samples),baseopt+(' '+flags if flags else ''),'--geometry --tight'+(' --no-pack' if samples else ''))
        samples.append(row)
        (root/'tuning.json').write_text(json.dumps(samples,indent=2)+'\n')
    for flag in ('','-mno-accumulate-outgoing-args','-march=pentium3','-mtune=i486','-mtune=pentium','-mtune=athlon',
                 '-fipa-pta','-fno-inline-functions-called-once','-fno-inline-functions','-fno-schedule-insns2',
                 '-fno-reorder-blocks','-fno-tree-loop-optimize','-fno-if-conversion -fno-if-conversion2',
                 '-mbranch-cost=1','-mbranch-cost=5','-fno-tree-switch-conversion',
                 '--param=case-values-threshold=3','--param=jump-table-max-growth-ratio-for-size=600',
                 '--param=jump-table-max-growth-ratio-for-size=150','-fwhole-program','-fno-ipa-sra',
                 '-fno-inline-small-functions','-fno-tree-ter','-mstringop-strategy=rep_byte'):
        add(flag)
    best=samples[0]
    for row in sorted((s for s in samples if s and s['text']<best['text']),key=lambda z:z['text']):
        if best==samples[0]:best=row;continue
        flag=row['options'][len(baseopt)+1:]
        if 'mtune=' in best['options'][len(baseopt):] and 'mtune=' in flag:continue
        add(best['options'][len(baseopt)+1:]+' '+flag)
        if samples[-1] and samples[-1]['text']<best['text']:best=samples[-1]
    print('Winner',best)
if __name__=='__main__':explore()
