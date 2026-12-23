# SPDX-License-Identifier: GPL-2.0-or-later
"""Rebuild and measure one or all of the feature-matched Win32 configurations."""
from pathlib import Path
import argparse,sys,os,subprocess,json,hashlib,shutil
from measure import measure
from tune import baseopt
base=Path(__file__).resolve().parent
os.chdir(base)
winner=baseopt+' --param=jump-table-max-growth-ratio-for-size=600 -fipa-pta -fno-if-conversion -fno-if-conversion2 --param=case-values-threshold=3 -mstringop-strategy=rep_byte -mbranch-cost=1'
stock_flags='-Oz -flto'
profiles={
    'ordinary':(stock_flags,'--crt'),
    'native':(stock_flags,''),
    'smallfile':(winner,'--tight'),
    'indexed':(winner,'--tight --prepared'),
    'matchedcrt':(stock_flags,'--tight --geometry --crt'),
    'matched':(stock_flags,'--tight --geometry'),
    'smallcode':(winner,'--tight --geometry'),
}
def run(name,wad,source,check):
    opts,mode=profiles[name]
    path=Path('output')/name
    path.mkdir(parents=True,exist_ok=True)
    exe=path/'chocolate-e1.exe'
    command=[sys.executable,'-u','make_e1.py','--name',name,'--opt',opts,'--source',source,'--wad',wad]+mode.split()
    with (path/'build.log').open('wb') as log:subprocess.run(command,stdout=log,stderr=-2,check=True)
    stats=measure(exe)
    stats.update(options=opts,mode=mode)
    assert stats['aslr'] and stats['nx'] and stats['timestamp'] in (0,1735689600)
    sweep=stats['disassembly']
    assert sweep['bad']==0 and sweep['unresolved_direct_targets']==0
    if '--crt' not in mode:
        assert set(stats['libraries'])=={'kernel32.dll','user32.dll','gdi32.dll','winmm.dll'}
    folder=Path(('mapped' if '--geometry' in mode else 'prepped' if '--prepared' in mode else 'work')+('-fixed' if '--tight' in mode else ''))
    assets=(folder/'episode.bin').read_bytes()
    assert exe.read_bytes().count(assets)==1
    stats['resource_payload']=len(assets)
    stats['resource_sha256']=hashlib.sha256(assets).hexdigest()
    for table in ('actors','layout'):
        data=folder/(table+'.json')
        if data.exists():stats[table]=json.loads(data.read_text())
    (path/'metrics.json').write_text(json.dumps(stats,indent=2)+'\n')
    print(name,stats['text_bytes'],'text',sweep['rows'],'rows',stats['file_bytes'],'bytes',stats['sha256'],flush=True)
    subprocess.run([exe,'-selftest'],timeout=15,check=True)
    if check!='none':
        with (path/'checks.log').open('wb') as log:
            def verify(script,*args):
                subprocess.run([sys.executable,'-u',f'tests/{script}.py',exe,*args],stdout=log,stderr=-2,check=True)
            if check=='full':
                verify('demos','--all','--wad',wad)
                verify('verify','--long','--window')
                verify('world')
            verify('journeys','--reference','tests/routes.json',*(['--no-pixels'] if check=='quick' else []))
        print(name,check,'checks passed',flush=True)
    return stats
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('profile',choices=['all',*profiles],nargs='?',default='smallcode')
    p.add_argument('--source',type=Path,default=base/'../../reference/chocolate-doom')
    p.add_argument('--wad',type=Path,default=base/'../../third_party/doom_shareware/doom1.wad')
    p.add_argument('--check',choices=['none','quick','routes','full'],default='quick')
    a=p.parse_args()
    names=list(profiles) if a.profile=='all' else [a.profile]
    for name in names:run(name,a.wad.resolve(),a.source.resolve(),a.check)
