# SPDX-License-Identifier: GPL-2.0-or-later
"""Run within a fresh working directory using the 32-bit MinGW toolchain."""
from pathlib import Path
from subprocess import run,check_output
import argparse,os,shutil,sys,hashlib
import pack,edition
base=Path(__file__).resolve().parent
REV='410d96855b5df5410ff591a90efeafa889119224'
p=argparse.ArgumentParser()
p.add_argument('--wad',type=Path,default=base/'../../third_party/doom_shareware/doom1.wad')
p.add_argument('--source',type=Path,default=base/'../../reference/chocolate-doom')
p.add_argument('--name',default='e1')
p.add_argument('--opt',default='-Oz -flto')
p.add_argument('--link',default='')
p.add_argument('--crt',action='store_true')
p.add_argument('--prepared',action='store_true',help='Resolve maps, sprites and wall columns before compilation.')
p.add_argument('--geometry',action='store_true',help='Also prepare fixed-point geometry and line tables.')
p.add_argument('--tight',action='store_true',help='Compact state/actor tables and specialize a 320x168 viewport.')
p.add_argument('--no-pack',action='store_true')
p.add_argument('--objects',action='store_true')
a=p.parse_args()
if a.geometry:a.prepared=True
os.chdir(base)
os.environ.update(SOURCE_DATE_EPOCH='1735689600',LC_ALL='C')
assert a.name.replace('-','').isalnum()
assert check_output(['gcc.exe','-dumpmachine']).strip()==b'i686-w64-mingw32'
up=Path('upstream')
if not (up/'src/doom').is_dir():
    up.mkdir(exist_ok=True)
    run(['git','-C',a.source.resolve(),'archive','--format=tar','-o',(base/'upstream.tar').resolve(),REV],check=True)
    run(['tar.exe','-xf','upstream.tar','-C',up],check=True)
w=Path(('mapped' if a.geometry else 'prepped' if a.prepared else 'work')+('-fixed' if a.tight else ''))
w.mkdir(exist_ok=True)
if not a.no_pack:
    sets=pack.prepare(a.wad,w,up/'src',a.prepared,a.geometry)
    import json
    (w/'features.json').write_text(json.dumps([sorted(s) for s in sets]))
else:
    import json
    sets=[set(s) for s in json.loads((w/'features.json').read_text())]
core=edition.project(up,w/'src',sets,a.prepared,a.geometry,a.tight)
sources=core+sorted(Path('port').glob('*.c'))
out=Path('output')/a.name
out.mkdir(parents=True,exist_ok=True)
flags=a.opt+' -std=gnu99 -DNDEBUG -fwrapv -fno-strict-aliasing -fno-common -Wall -Wno-unused-variable -Wno-unused-but-set-variable -Wno-unused-function -Wno-switch'
flags+=f' -I{w}/src/doom -I{w}/src -Iport -I{w}'
if a.prepared:flags+=' -DPREPARED'
if a.tight:flags+=' -DE1_TIGHT'
flags+=' -Werror=implicit-function-declaration -Werror=incompatible-pointer-types'
link=a.link+' -mwindows -Wl,--gc-sections,--no-insert-timestamp,-Map,'+out.as_posix()+'/chocolate-e1.map'
if a.crt:
    sources=[f for f in sources if f.name!='runtime.c']
    flags+=' -DUSE_CRT'
else:
    link+=' -nostdlib -Wl,-e,_e1main'
rules=f'''
ninja_required_version = 1.10
builddir = {out.as_posix()}
rule cc
  command = gcc.exe {flags} $extra -MMD -MF $out.d -c $in -o $out
  depfile = $out.d
  deps = gcc
rule rc
  command = windres.exe -I {w} -i {w}/game.rc -O coff -o $out
rule ld
  command = gcc.exe {flags} {link} -o $out $in -lwinmm -lgdi32 -luser32 -lkernel32 -lgcc
rule strip
  command = strip.exe --strip-all -o $out $in
'''
objs=[]
for f in sources:
    obj=out.as_posix()+'/'+f.stem+'.o'
    objs.append(obj)
    rules+='build '+obj+': cc '+f.as_posix()+'\n'
    if f.name=='runtime.c':
        rules+='  extra = -fno-builtin -fno-lto -fno-tree-loop-distribute-patterns\n'
obj=out.as_posix()+'/episode.o'
rules+='build '+obj+f': rc {w}/game.rc {w}/episode.bin {w}/face.ico\n'
objs.append(obj)
debug=out.as_posix()+'/symbols.exe'
exe=out.as_posix()+'/chocolate-e1.exe'
rules+='build '+debug+': ld '+' '.join(objs)+'\n'
rules+='build '+exe+': strip '+debug+'\n'
rules+='build objects: phony '+' '.join(objs)+'\n'
edition.write(out/'build.ninja',rules)
run(['ninja.exe','-j','6','-k','15','-f',out/'build.ninja','objects' if a.objects else exe],check=True)
if not a.objects:
    data=Path(exe).read_bytes()
    print(exe,len(data),hashlib.sha256(data).hexdigest())
    print(next(s for s in check_output(['objdump.exe','-h',exe]).decode().splitlines() if '.text' in s))
