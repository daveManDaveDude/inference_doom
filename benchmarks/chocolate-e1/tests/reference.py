# SPDX-License-Identifier: GPL-2.0-or-later
"""Build an observer on a fresh Chocolate Doom 3.1.1 tree. Never link this into E1."""
from pathlib import Path
import os, shutil, struct, subprocess, sys, hashlib, argparse
base=Path(__file__).resolve().parents[1]
os.chdir(base)
os.environ.update(LC_ALL='C', SOURCE_DATE_EPOCH='1735689600')
source=base/'observer-src'
build=base/'observer-build'
arguments=argparse.ArgumentParser()
arguments.add_argument('--wad',type=Path,default=base/'../../third_party/doom_shareware/doom1.wad')
arguments.add_argument('--mode',choices=['stock','mapped','guarded','repeat'],default='stock')
opts=arguments.parse_args()
wad=opts.wad.resolve()
assert hashlib.sha256(wad.read_bytes()).hexdigest()=='1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771'
if not source.exists(): shutil.copytree('upstream',source)
# Capture the indexed view and status bar immediately before HU messages.
src=Path('upstream/src/doom/d_main.c').read_text()
i=src.index('D_Display (void)')
i=src.rfind('\n',0,i)+1
print('Observer mode',opts.mode,flush=True)
code=r'''
#include "sample.h"
static void sample_ordinary_frame(void)
{
    static FILE *logfile;
    int v[E1_FIELDS];
    if (!logfile) logfile = fopen("reference.bin","wb");
    if (viewwidth != 320 || viewheight != 168 || !logfile)
        I_Error("Unexpected view or output");
    e1_sample(v);
    if (fwrite(v,sizeof(v),1,logfile)!=1 ||
        fwrite(I_VideoBuffer,320*200,1,logfile)!=1)
        I_Error("Trace write failed");
}

'''
src=src[:i]+code+src[i:]
old='R_RenderPlayerView (&players[displayplayer]);'
assert src.count(old)==1
src=src.replace(old,'{ '+old+' sample_ordinary_frame(); }')
file=source/'src/doom/d_main.c'
if file.read_text()!=src: file.write_text(src)
shutil.copy2('port/sample.h',file.with_name('sample.h'))
game=Path('upstream/src/doom/g_game.c').read_text()
hook='''
        {
            static FILE *log;
            int v[E1_FIELDS];
            if (!log) log=fopen("states.bin","wb");
            e1_sample(v);
            if (!log || fwrite(v,sizeof(v),1,log)!=1) I_Error("State write failed");
        }
'''
assert game.count('ST_Ticker ();')==1
game=game.replace('#include "g_game.h"','#include "g_game.h"\n#include "sample.h"')
game=game.replace('ST_Ticker ();','ST_Ticker ();'+hook)
gamefile=file.with_name('g_game.c')
if gamefile.read_text()!=game: gamefile.write_text(game)
# Optional third control. Only in this control, give the column sampler a
# defined zero-filled tail for its fixed 0..127 window beyond a short texture.
rsrc=Path('upstream/src/doom/r_data.c').read_text()
if opts.mode=='guarded':
    marker='Z_Malloc (texturecompositesize[texnum],'
    assert rsrc.count(marker)==1
    rsrc=rsrc.replace(marker,'Z_Malloc (texturecompositesize[texnum]+128,')
    marker='collump = texturecolumnlump[texnum];'
    rsrc=rsrc.replace(marker,'memset(block+texturecompositesize[texnum],0,128);\n    '+marker,1)
rfile=file.with_name('r_data.c')
if rfile.read_text()!=rsrc:rfile.write_text(rsrc)
def run(*args):
    subprocess.run(args,check=True)
if not (build/'build.ninja').exists():
    run('cmake.exe','-G','Ninja','-S',source,'-B',build,
        '-DCMAKE_C_COMPILER=C:/msys64/mingw32/bin/gcc.exe',
        '-DCMAKE_BUILD_TYPE=MinSizeRel','-DCMAKE_C_FLAGS_MINSIZEREL=-Oz -flto -DNDEBUG',
        '-DCMAKE_EXE_LINKER_FLAGS=-Wl,--no-insert-timestamp,--gc-sections')
run('cmake.exe','--build',build,'--target','chocolate-doom','--parallel','6')
env=dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", SDL_RENDER_DRIVER="software")
for i,n in enumerate([5026,3836,2134],1):
    prefix={'stock':'demo','repeat':'cached'}.get(opts.mode,opts.mode)
    extra=['-mmap'] if opts.mode in ('mapped','guarded') else []
    work=base/'proof'/f'{prefix}{i}'
    work.mkdir(parents=True,exist_ok=True)
    (work/'default.cfg').write_text('screenblocks 10\ndetaillevel 0\n')
    (work/'extra.cfg').write_text('force_software_renderer 1\nsmooth_pixel_scaling 0\nshow_endoom 0\nmusic_pack_path "."\nautoload_path "."\n')
    t=subprocess.run([build/'src/chocolate-doom.exe','-iwad',str(wad),'-config','default.cfg','-extraconfig','extra.cfg',
                      '-nogui','-noautoload','-window','-nomouse','-nojoy','-nosound',*extra,'-timedemo',f'demo{i}'],
                     cwd=work,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
    (work/'observer.txt').write_bytes(t.stdout)
    assert f'timed {n} gametics'.encode() in t.stdout,t.stdout
    f=work/'reference.bin'
    assert (work/'states.bin').stat().st_size==n*96
    assert f.stat().st_size==(n-1)*64096
    print(f'DEMO{i} {n} states and {n-1} indexed frames',flush=True)
