# SPDX-License-Identifier: GPL-2.0-or-later
"""Prepare a new process and a clean copy of the original 20-method benchmark."""
from pathlib import Path
import hashlib,json,os,shutil,struct,subprocess,sys
import manual
root=Path(__file__).resolve().parent
work=root.parent/'pickup-confirm'
os.chdir(root)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def run(args,log=None):
    t=subprocess.run(args,cwd=work,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    print(t.stdout,flush=True)
    t.check_returncode()
    if log:(work/log).write_text(t.stdout)
def verify():
    assert not work.is_symlink() and work.resolve()==work and work!=root
    assert (work/'.original-experiment').read_text()==str(root)
    for f in ('bench.c','sample.h','meter.h','commands.dat','calls.dat','holdout.hex','both.hex','collect-front.hex','collect-end.hex'):
        assert sha(work/f)==sha(root/f),f
    old=read(root/'identity.json')
    new=read(work/'identity.json')
    assert sha(work/'bench.exe')==new['files']['bench.exe']
    assert sha(work/'capture.exe')==new['files']['capture.exe']
    assert new['files']['DOOM.exe']==old['files']['DOOM.exe']==sha(root.parent/'DOOM.exe')
    for key,digest in old['shared_kernel_digests'].items():
        if key!='aligned':assert new['shared_kernel_digests'][key]==digest
    a,af,x=manual.candidates('mechanism')['both']
    b,bf,y=manual.candidates('holdout')['balanced']
    assert len(x)==len(y)==422 and af==bf
    assert x[:0x13f]==y[:0x13f] and x[0x143:]==y[0x143:]
    for va,data in ((a,x),(b,y)):
        assert data[0x13e]==0xe8 and va+0x143+struct.unpack_from('<i',data,0x13f)[0]==0x4031f5
    assert new['shared_kernel_digests']['balanced']==hashlib.sha256(y).hexdigest()
    assert read(work/'trial.json')=={'balanced':read(root/'pixels.json')['astra']}
def prepare():
    if work.exists():
        assert work.resolve()==work and not work.is_symlink()
        assert (work/'.original-experiment').read_text()==str(root)
        assert not (work/'repeat.csv').exists(), 'Keep the measured data. Use another checkout for a fresh run.'
    else:
        work.mkdir()
        (work/'.original-experiment').write_text(str(root))
    for f in ('build.py manual.py holdout.hex xy.hex xy-nine.hex body.hex sse-body.hex finish.hex '
              'collect-front.hex collect-end.hex both.hex bench.c sample.h meter.h pickup.c common.h '
              'cases.h layout.h game.S validate.c registers.S trace.c step.S audit.py calls.dat '
              'capture.c routes.py identity.py commands.dat').split():
        shutil.copyfile(root/f,work/f)
    py=[sys.executable,'-B']
    run([*py,'build.py','prep-holdout','capture','validate','trace','bench'])
    run([str(work/'validate.exe')],'validation.log')
    run([str(work/'trace.exe')],'trace.log')
    run([*py,'audit.py'],'audit.log')
    run([*py,'identity.py'])
    run([*py,'routes.py','--pixels','balanced'])
    verify()
    for f in ('sizes.csv','instructions.csv','identity.json','variants.json','validation.log','trace.log','audit.log'):
        shutil.copyfile(work/f,root/('holdout_'+f))
    shutil.copyfile(work/'trial.json',root/'holdout_pixels.json')
    shutil.copyfile(work/'balanced.disasm.txt',root/'balanced.disasm.txt')
    print('Verified all paired control kernels, input files and new 422-byte copy.',flush=True)
def collect(full=False):
    verify()
    assert read(work/'identity.json')==read(root/'holdout_identity.json')
    if full:shutil.copyfile(work/'confirmed.csv',root/'final40.csv')
    else:shutil.copyfile(work/'repeat.csv',root/'holdout.csv')
    print('Collected fresh 20-method measurement from',work)
if __name__=='__main__':
    assert len(sys.argv)==2
    {'prepare':prepare,'collect':collect,'full':lambda:collect(True)}[sys.argv[1]]()
