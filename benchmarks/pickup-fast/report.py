"""Render the measurement report using only portable files in this directory."""
from pathlib import Path
import os,csv,json,re
from statistics import median
from items import table as item_table
os.chdir(Path(__file__).resolve().parent)

def read(n):
    with open(n+'.csv',newline='') as f:return list(csv.DictReader(f))
def js(n):return json.loads(Path(n+'.json').read_text())
def index(r):return r['work'],r['name'],r['abi']
sizes={r['name']:r for r in read('sizes')}
summary={index(r):r for r in read('summary')}
instructions={index(r):r for r in read('dynamic')}
pairs={(r['work'],r['name'],r['baseline'],r['metric']):r for r in read('paired') if r['abi']=='game'}
stats=js('sampling')
standalone=js('standalone')
audits=js('game_audit')
impl={'astra':'Astra original','fast':'Astra 421 (SSE2)','nine':'Astra 419 (SSE2)',
      'sse':'Astra 422 (SSE)','aligned':'Astra 421 (aligned)','balanced':'Astra 422 (SSE2)',
      'esi_sp':'GCC -O3 (ESI)','esi_sz':'GCC -Oz (ESI)',
      'gcc_sz':'GCC -Oz','gcc_sp':'GCC -O3','clang_sz':'Clang -Oz','clang_sp':'Clang -O3',
      'msvc_sz':'MSVC /O1','msvc_sp':'MSVC /O2','blank':'Empty driver'}
works={'routes':'Full recording','miss':'Repeated misses','near':'Within XY reach',
       'taken':'Recorded collections','items':'All 25 types'}
labels={'windows_cycles':'Thread cycles','boost_cycles_est':'Est. core clocks',
        'ns':'Elapsed time','core_nj':'Core energy','package_nj':'Package energy'}
candidates=['fast','nine','sse']
headline=['astra','esi_sp','esi_sz','fast','nine','sse','aligned','blank']
compilers=['esi_sp','esi_sz','gcc_sp','gcc_sz','clang_sp','clang_sz','msvc_sp','msvc_sz']
display=['astra',*candidates,'aligned',*compilers]
def size(n,k='game_bytes'):return int(sizes[n][k])
def metric(n,k,w='routes',a='game'):return float(summary[w,n,a][k])
def count(n,w='routes',a='game'):return int(instructions[w,n,a]['total'])
def paired(n,k,w='routes',control='esi_sp'):
    return pairs[w,n,control,k]
def interval(n,k,w='routes',control='esi_sp',digits=1):
    r=paired(n,k,w,control)
    v,lo,hi=[float(r[t+'_percent']) for t in ('median','lower','upper')]
    return f'{v:+.{digits}f}% [{lo:+.{digits}f}, {hi:+.{digits}f}]'
def change(n,k,w='routes',control='esi_sp'):
    v=float(paired(n,k,w,control)['median_percent'])
    if abs(v)<0.05:return 'within 0.05% of the comparison value'
    return f'{abs(v):.1f}% '+('lower' if v<0 else 'higher')
def benefit(n,w='routes',control='esi_sp'):
    diff=[float(paired(n,k,w,control)['upper_percent']) for k in ('windows_cycles','ns','core_nj')]
    return max(diff)<0
def timing(n,w='routes',a='game'):
    x=summary[w,n,a]
    return [impl[n],x['samples'],f"{float(x['instructions']):.3f}",
           f"{float(x['windows_cycles']):.3f}",f"{float(x['boost_cycles_est']):.3f}",
           f"{float(x['ns']):.3f}",f"{float(x['core_nj']):.2f}",f"{float(x['package_nj']):.2f}"]
out=[]
def line(text=''):out.append(text)
def paragraph(text):line(text);line()
def table(head,rows,nt=1):
    def row(parts):line('| '+' | '.join(map(str,parts))+' |')
    row(head)
    row(['---']*nt+['---:']*(len(head)-nt))
    for r in rows:
        assert len(r)==len(head)
        row(r)
    line()

paragraph('# Can hand-written x86 beat GCC inside 422 bytes?')
paragraph('Inference DOOM v2.2.0 · Windows x86 · AMD Ryzen 7 8700F · 23 December 2026')
if Path('final40_sampling.json').exists():
    more={(r['work'],r['metric']):float(r['median_percent']) for r in read('final40_paired')
          if r['name']=='balanced' and r['baseline']=='esi_sp' and r['abi']=='game'}
    paragraph('**[Final 422-byte copy and fresh comparison](FOLLOWUP.md)**  '
              f'The fourth version keeps the nine-instruction miss and improves successful pickups. Against GCC -O3 (ESI), '
              f'thread cycles changed by {more["routes","windows_cycles"]:+.1f}% and core energy by {more["routes","core_nj"]:+.1f}% across the recording. '
              f'Among successful pickups the changes were {more["taken","windows_cycles"]:+.1f}% and {more["taken","core_nj"]:+.1f}%. '
              'These 40 new rounds and their separate 20-round check are independent of the initial measurements.')
paragraph('## Initial comparison')
g='esi_sp'
f='fast'
main='**Yes on the recorded calls.** ' if benefit(f) else '**Recorded calls.** '
paragraph(main+f'Compared with the 1,302-byte GCC -O3 build using the game’s ESI interface, '
          f'the 421-byte copy’s **thread cycle count was {change(f,"windows_cycles")}** and **core energy per call was {change(f,"core_nj")}**. '
          f'Elapsed time was {change(f,"ns")}. All three alternatives fit the existing slot. The original game stays untouched.')
paragraph(f'Against the original 422-byte routine, thread cycles were {change(f,"windows_cycles",control="astra")} '
          f'and core energy was {change(f,"core_nj",control="astra")}. '
          f'The 419-byte alternative executed {count("nine"):,} instructions, '
          f'{(1-count("nine")/count(g))*100:.1f}% fewer than GCC -O3 (ESI) and '
          f'{(1-count("nine")/count("astra"))*100:.1f}% fewer than the original.')
paragraph('## The same 3,495,009 calls')
table(['Routine','Bytes','Static insns','Executed insns','Thread cycles','ns','Core nJ','Package nJ'],
      [[impl[n],size(n),size(n,'static_game'),f'{count(n):,}',*timing(n)[3:4],*timing(n)[5:]] for n in headline if n!='blank'])
paragraph(f'All times, cycles and energies are medians per call including the common driver and input staging. '
          f'The empty driver measured {metric("blank","windows_cycles"):.3f} thread cycles, '
          f'{metric("blank","ns"):.3f} ns and {metric("blank","core_nj"):.2f} nJ on the core. '
          'The instruction totals count the routine and callees alone. The percentage comparisons use within-round ratios, so they can differ slightly from ratios of displayed medians.')
paragraph('## What changed')
def miss_path(n):
    text=Path(n+'.disasm.txt').read_text()
    code={int(a,16):(bytes.fromhex(b),op,operands.strip()) for a,b,op,operands in
          re.findall(r'^\s*([0-9a-f]+):\t([0-9a-f ]+)\t(\S+)([^\n]*)',text,re.M)}
    addr={'astra':0x4022d3,'esi_sp':0x490000}.get(n,min(code))
    path=[]
    while True:
        b,op,arg=code[addr]
        path.append((addr,b,op,arg))
        if op=='ret':break
        addr=int(arg.split()[0],16) if op=='ja' else addr+len(b)
        assert len(path)<=size(n,'miss_game')
    assert len(path)==size(n,'miss_game')
    return path
hot={n:miss_path(n) for n in ('astra','esi_sp','fast','nine','sse')}
table(['Distance miss','Instructions','Instruction bytes','Register saves','Miss exit'],
      [[f'[{impl[n]}]({n}.disasm.txt)',len(p),sum(len(b) for _,b,_,_ in p),
        'PUSHAD' if any(k=='pusha' for _,_,k,_ in p) else 'None',
        'Taken JA' if any(k=='ja' for _,_,k,_ in p) else 'Fall through'] for n,p in hot.items()])
paragraph('A distance miss accounts for 3,494,693 of the recorded calls. The byte sum covers only instructions on that path, including the return. It is independent of how many cache lines the CPU actually reads.')
paragraph('The GCC lesson was to delay saving integer registers. A distance miss now returns before the first push. '
          'The main copy also loads each XY pair together, squares both components with single-precision SIMD and lets a miss fall through to RET. '
          'For close objects it starts the Z and ID loads early, saves only the six registers it changes, searches two rows per loop and shares the refill logic. '
          'The same 25 records are searched in the same order. [Annotated literal bytes](body.hex) · [Exact disassembly](fast.disasm.txt)')
paragraph('The 419-byte version changes just the shuffle in the distance test. One PSHUFD replaces MOVAPS and SHUFPS. '
          f'That removes exactly {count(f)-count("nine"):,} executed instructions across this replay. '
          f'Its median core energy was {metric("nine","core_nj"):.2f} nJ per call versus {metric(f,"core_nj"):.2f} nJ for the 421-byte version. '
          'The 422-byte SSE alternative retains the release’s CPU instruction-set requirement. The other two require SSE2.')
paragraph('## How repeatable was the result?')
paragraph('Each cell is the paired median percentage change from GCC -O3 (ESI), followed by a two-sided order-statistic interval with at least 95% nominal coverage. Negative means less. '
          'The primary comparison uses the 421-byte version on the full recording. Other comparisons explore sensitivity to placement, workload and instruction choice.')
table(['Routine','Thread cycles','Elapsed time','Core energy','Package energy'],
      [[impl[n],*[interval(n,k) for k in ('windows_cycles','ns','core_nj','package_nj')]]
       for n in ['astra',*candidates,'aligned']])
compared=paired(f,'windows_cycles')
energy=paired(f,'core_nj')
paragraph(f'The 421-byte copy used fewer thread cycles in {compared["faster_or_lower"]} of {compared["pairs"]} pairs and less core energy in '
          f'{energy["faster_or_lower"]} of {energy["pairs"]}. The aligned copy starts on the same 64 KiB boundary as GCC. '
          'The other entries reproduce the release’s offset within that boundary. The two 421-byte versions have identical instruction paths.')
paragraph('Comparing the two SSE2 shuffles directly, the 419-byte version changed thread cycles by '
          f'{interval("nine","windows_cycles",control="fast",digits=2)} and core energy by '
          f'{interval("nine","core_nj",control="fast",digits=2)} relative to the 421-byte version. '
          'One fewer executed instruction per call does not guarantee a proportional saving in either metric.')
paragraph('## Does it hold for actual collections?')
paragraph('Only 316 checks got past the initial XY test. Of those, 157 succeeded. The recordings collected 20 distinct types. '
          'The all-item test collects each of the 25 types ten times. The miss loop repeats a single 205-call block with no intervening state changes.')
table(['Cases','Calls per pass','421 thread cycles','GCC thread cycles','421 core nJ','GCC core nJ','Paired cycles','Paired core energy'],
      [[title,f'{stats["nominal_set_sizes"][w]:,}',f'{metric(f,"windows_cycles",w):.3f}',f'{metric(g,"windows_cycles",w):.3f}',
        f'{metric(f,"core_nj",w):.2f}',f'{metric(g,"core_nj",w):.2f}',
        interval(f,'windows_cycles',w,digits=2),interval(f,'core_nj',w)] for w,title in works.items()])
for w in ('taken','items','miss'):
    wins=[];uncertain=[];losses=[]
    for k,label in (('windows_cycles','thread cycles'),('ns','elapsed time'),('core_nj','core energy')):
        pair=paired(f,k,w)
        if float(pair['upper_percent'])<0:wins.append(label)
        elif float(pair['lower_percent'])>0:losses.append(label)
        else:uncertain.append(label)
    def words(x):
        if len(x)==3:return ', '.join(x[:-1])+' and '+x[-1]
        return ' and '.join(x)
    msg=[]
    if wins:msg.append('The comparison favours the 421-byte copy for '+words(wins)+'.')
    if losses:msg.append('The comparison favours GCC -O3 (ESI) for '+words(losses)+'.')
    if uncertain:msg.append('The interval includes zero for '+words(uncertain)+'.')
    paragraph(f'**{works[w]}**  '+ ' '.join(msg))
paragraph('The fastest C setting can change by workload. The table below independently selects the lowest median among the eight game-compatible C builds for each metric.')
rows=[]
for w,label in works.items():
    tc=min(compilers,key=lambda n:metric(n,'windows_cycles',w))
    ec=min(compilers,key=lambda n:metric(n,'core_nj',w))
    rows.append([label,impl[tc],f'{metric(tc,"windows_cycles",w):.3f}',impl[ec],f'{metric(ec,"core_nj",w):.2f}'])
table(['Cases','C cycle leader','Cycles','C energy leader','Core nJ'],rows)
paragraph('The tougher comparison for successful pickups is GCC -Oz (ESI). For just those 157 cases the 421-byte copy changed '
          f'thread cycles by {interval(f,"windows_cycles","taken","esi_sz",2)} and core energy by {interval(f,"core_nj","taken","esi_sz",2)}. '
          f'On all 25 item types, the same copy changed thread cycles by {interval(f,"windows_cycles","items","clang_sp",2)} '
          f'and core energy by {interval(f,"core_nj","items","clang_sp",2)} against Clang -O3.')
paragraph('## What it means in a game')
def scaled(base,k,scale):return (metric(base,k)-metric(f,k))*3495009/scale
paragraph(f'At these median batch rates, the 421-byte version saves about {scaled(g,"ns",1e6):.3f} ms and '
          f'{scaled(g,"core_nj",1e6):.2f} mJ of measured core energy across 32,014 ticks compared with GCC -O3 (ESI). '
          f'Compared with the original it saves about {scaled("astra","ns",1e6):.2f} ms and {scaled("astra","core_nj",1e6):.2f} mJ. '
          'These are scale estimates for pickup checks. Rendering, audio mixing and the rest of the game run between calls in real play. No whole-game FPS or battery-life improvement was measured.')
paragraph('A small, stable routine that dominates a measured workload is a reasonable place to test hand-written code. '
          'Here the clearest benefit is fitting the same slot while improving the cost of a frequent rejection. '
          'The code depends on a specific data layout, item table and instruction set. Future variants need the same equivalence checks and measurements on their target CPUs.')
paragraph('[Controlled follow-up tests](EXPERIMENTS.md) isolate the register saves and exit branch, then compare the timer and counter writes on successful pickups. These runs have separate data and are excluded from the primary estimates.')
paragraph('## Independent repeat')
if Path('repeat_sampling.json').exists():
    again=js('repeat_sampling')
    valid=[r for r in read('repeat_paired') if r['abi']=='game' and r['baseline']=='esi_sp']
    rr={(r['work'],r['name'],r['metric']):r for r in valid}
    def fmt2(n,key,w):
        row=rr[w,n,key]
        return '{:+.2f}% [{:+.2f}, {:+.2f}]'.format(*(float(row[s+'_percent']) for s in ('median','lower','upper')))
    paragraph(f'A separate process ran {again["rounds"]} more rounds with seed 0x6ab21473, placing each method in every position once per workload. '
              f'It retained {again["accepted"]:,} samples and rejected {again["rejected"]:,} attempts. '
              f'The number of missing samples was {again["missing"]}. '
              'The table uses this second run alone. No samples are pooled or substituted into the main run. [Raw repeat](repeat.csv) · [Repeat medians](repeat_summary.csv) · [All repeat comparisons](repeat_paired.csv)')
    rows=[]
    for n in ['fast','nine','sse','aligned']:
        r=rr['routes',n,'windows_cycles']
        rows.append([impl[n],r['pairs'],*[fmt2(n,k,'routes') for k in ('windows_cycles','ns','core_nj','package_nj')]])
    table(['Routine on recorded calls','Pairs','Thread cycles','Elapsed time','Core energy','Package energy'],rows)
    rows=[[label,rr[w,f,'windows_cycles']['pairs'],*[fmt2(f,k,w) for k in ('windows_cycles','ns','core_nj')]] for w,label in works.items()]
    table(['421-byte version','Pairs','Thread cycles','Elapsed time','Core energy'],rows)
    repeat_missed=[r for r in read('repeat') if r['ok']=='0' and r['attempt']=='5']
    if repeat_missed:
        detail=', '.join(f"{impl[r['name']]} ({r['abi']}), {works[r['work']].lower()}, round {int(r['round'])+1}" for r in repeat_missed)
        paragraph('Missing after the retry limit in the repeat run were the following cases. '+detail+'.')
    vs421=[r for r in read('repeat_paired') if r['name']=='nine' and r['baseline']=='fast' and r['work']=='routes' and r['abi']=='game']
    elapsed={r['metric']:r for r in vs421}
    def diff(key):
        return '{:+.2f}% [{:+.2f}, {:+.2f}]'.format(*(float(elapsed[key][s+'_percent']) for s in ('median','lower','upper')))
    paragraph(f'In this repeat the 419-byte routine changed thread cycles by {diff("windows_cycles")} and core energy by {diff("core_nj")} relative to the 421-byte routine on the full recording.')
else:paragraph('The repeat dataset is not present in this working directory.')
paragraph('## Equivalence and size')
paragraph('The four standalone game copies, the initial 13 harness configurations and the [final test routine](holdout_pixels.json) matched the original state, PCM and BGRA hashes for 32,014 frames. '
          'The four playable copies also passed the original quickload, save-byte, controls, audio, intermission, Nightmare, hidden window and screen checks. '
          'The snapshot tests covered every replay call, 250 synthetic pickups, 143,360 deterministic edge cases, all 65,536 low-word identifiers and 65,536 high-word aliases. '
          '[Full instructions](README.md) · [Frame hashes](pixels.json) · [Register and state checks](validation.log) · [Kernel fingerprints](identity.json)')
paragraph('Each game copy is 8,699,904 bytes. Only the 422-byte pickup slot and its eight HIGHLOW records differ. '
          'The shorter routines leave explicit padding inside the slot, keeping all following code at its existing address. '
          'Each EXE has 564 code relocations and 50,675 asset relocations. [Complete disassembly audit](game_audit.json) · [File hashes](standalone.json)')
table(['Game','Active code bytes','Static instructions','Direct branches and calls','Unused slot bytes'],
      [['Original','15,680','4,762','1,073',0]]+
      [[impl[n],f'{audits[n]["code_bytes"]:,}',f'{audits[n]["instructions"]:,}',f'{audits[n]["branches"]:,}',standalone[n]['padding']] for n in candidates+['balanced']])
paragraph('Body bytes include private refill logic and internal alignment. Game bytes add entry and sound adapters. '
          'The 104-byte table and the shared 44-byte sound queue are identical and excluded. The dynamic counts include those sound instructions whenever reached. '
          'Each static instruction is counted once even if it runs many times. [All sizes](sizes.csv) · [Per-type instructions](items.csv) · [Executed totals](dynamic.csv)')
table(['Build','Body B','Game B','Static insns','Fixups','Miss insns','Full replay','157 collected','250 all-item'],
      [[impl[n],size(n,'body_bytes'),size(n),size(n,'static_game'),size(n,'body_fixups'),size(n,'miss_game'),
        f'{count(n):,}',f'{count(n,"taken"):,}',f'{count(n,"items"):,}'] for n in display])
small=min(compilers,key=size)
paragraph(f'The smallest game-compatible C build was {impl[small]} at {size(small)} bytes. The 421-byte copy saves {size(small)-size(f)} bytes '
          f'({100*(1-size(f)/size(small)):.1f}%) against it and {size(g)-size(f)} bytes ({100*(1-size(f)/size(g)):.1f}%) against GCC -O3 (ESI). '
          'The original used compact PUSHAD and POPAD instructions. Saving individual registers on the less frequent path raises the static count even as the routine gets shorter.')
paragraph('## Measurement record')
paragraph(f'The main test scheduled {stats["rounds"]} rounds with 20 methods in each of five workloads. '
          f'{stats["accepted"]:,} windows passed and {stats["rejected"]:,} attempts were rejected. '
          f'The run had {stats["missing"]:,} missing '+('sample. ' if stats["missing"]==1 else 'samples. ')+
          f'Accepted windows covered {stats["calls"]:,} calls and lasted a median {1000*stats["seconds"][2]:.0f} ms. '
          'Rejected attempts stay in the raw data. Comparisons use rounds with two accepted samples. [Raw observations](confirmed.csv) · [Summary](summary.csv) · [Paired comparisons](paired.csv) · [Sampling](sampling.json)')
missing=[r for r in read('confirmed') if r['ok']=='0' and r['attempt']=='5']
if missing:
    detail=', '.join(f"{impl[r['name']]} ({r['abi']}), {works[r['work']].lower()}, round {int(r['round'])+1}" for r in missing)
    paragraph('The five-attempt limit was reached for '+detail+'. Round numbering here starts at one.')
paragraph(f'Windows thread cycles tracked a {stats["tsc_mhz"][2]/1000:.2f} GHz reference clock on this machine. The median measured CPU frequency was '
          f'{stats["mhz"][2]/1000:.2f} GHz. Estimated core clocks use elapsed time, measured frequency and scheduled fraction. '
          'The host did not expose direct per-thread PMU cycle counts. The energy meters measure physical core 6 and the entire CPU package. '
          'Both include background activity. The package includes the core, so the two readings must be kept separate.')
paragraph('The tables below give per-call medians. Thread cycles, estimated clocks, elapsed time and energy include the same driver and workload setup. '
          'The empty row uses a bare return. The six direct rows omit the register-preserving entry adapter and use a different caller contract. '
          'The fastest measured changes can be small relative to loop and staging costs.')
head=['Method','Samples','Insns','Thread cycles','Est. clocks','ns','Core nJ','Package nJ']
for w,title in works.items():
    paragraph('### '+title)
    table(head,[timing(n,w) for n in display+['blank']])
    paragraph('Direct fastcall controls')
    table(head,[timing(n,w,'direct') for n in compilers if (w,n,'direct') in summary])
paragraph('## Reproduction')
paragraph('The local baseline commit is **b7002d9**. '
          'The comparison copies live outside the release sources. See [the build and measurement guide](README.md) for the literal bytes, commands, sampling rules and counting method.')
Path('RESULTS.md').write_text('\n'.join(out),encoding='utf-8')
print('Rendered RESULTS.md with',len(out),'lines.')
