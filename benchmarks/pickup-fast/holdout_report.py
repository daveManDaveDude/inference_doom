# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the final comparison from its own windows and native instruction traces."""
from pathlib import Path
import csv,json,os
os.chdir(Path(__file__).resolve().parent)
def rows(stem,run='final40'):
    filename=('holdout' if stem=='sizes' else run)+('_'+stem if stem else '')+'.csv'
    with open(filename,newline='') as f:
        return list(csv.DictReader(f))
def js(stem):return json.loads(Path(stem+'.json').read_text())
def key(r):return r['work'],r['name'],r['abi']
stats=js('final40_sampling')
short=js('holdout_sampling')
data={key(r):r for r in rows('summary')}
dynamic={key(r):r for r in rows('dynamic')}
sizes={r['name']:r for r in rows('sizes')}
pairs={(r['work'],r['baseline'],r['metric']):r for r in rows('paired') if r['abi']=='game' and r['name']=='balanced'}
assert stats['input']=='final40.csv' and stats['rounds']==40 and len(data)==100
assert short['input']=='holdout.csv' and short['rounds']==20
assert rows('dynamic')==rows('dynamic','holdout')
other={(r['work'],r['baseline'],r['metric']):r for r in rows('paired','holdout') if r['abi']=='game' and r['name']=='balanced'}
names={'balanced':'Astra 422 SSE2','astra':'Astra original','esi_sp':'GCC -O3 ESI','esi_sz':'GCC -Oz ESI',
       'fast':'Astra 421 SSE2','nine':'Astra 419 SSE2','sse':'Astra 422 SSE','blank':'Empty driver',
       'gcc_sz':'GCC -Oz','gcc_sp':'GCC -O3','clang_sz':'Clang -Oz','clang_sp':'Clang -O3',
       'msvc_sz':'MSVC /O1','msvc_sp':'MSVC /O2'}
compilers='esi_sp esi_sz gcc_sz gcc_sp clang_sz clang_sp msvc_sz msvc_sp'.split()
works={'routes':'All recorded checks','miss':'Repeated misses','near':'Within XY reach',
       'taken':'Successful pickups','items':'All 25 types'}
fields=['windows_cycles','boost_cycles_est','ns','core_nj','package_nj']
f='balanced'
g='esi_sp'
def metric(n,k,w='routes',a='game'):return float(data[w,n,a][k])
def size(n,k='game_bytes'):return int(sizes[n][k])
def ins(n,w='routes',a='game'):return int(dynamic[w,n,a]['total'])
def delta(k,w='routes',b=g):return float(pairs[w,b,k]['median_percent'])
def change(k,w='routes',b=g):
    z=delta(k,w,b)
    if abs(z)<.05:return 'within 0.05% of the control'
    return f'{abs(z):.1f}% '+('lower' if z<0 else 'higher')
def interval(w,b,k,source=pairs):
    r=source[w,b,k]
    return '{:+.2f}% [{:+.2f}, {:+.2f}]'.format(*(float(r[t+'_percent']) for t in ('median','lower','upper')))
def score(w,b,k,source=pairs):
    r=source[w,b,k]
    return r['faster_or_lower']+'/'+r['pairs']
def timing(w,n,a='game'):
    row=data[w,n,a]
    return [names[n],row['samples'],f'{float(row["instructions"]):.3f}',
            *[f'{float(row[k]):.3f}' for k in fields]]
def distinguish(w,b,k):
    r=pairs[w,b,k]
    if float(r['upper_percent'])<0:return 'lower'
    if float(r['lower_percent'])>0:return 'higher'
    return 'inconclusive'
out=[]
def p(t):out.extend([t,''])
def table(head,rr,nt=1):
    def row(cols):
        assert len(cols)==len(head)
        out.append('| '+' | '.join(map(str,cols))+' |')
    row(head)
    row(['---']*nt+['---:']*(len(head)-nt))
    for r in rr:row(r)
    out.append('')
p('# Final 422-byte pickup routine')
p('Inference DOOM v2.2.0 · Windows x86 · Ryzen 7 8700F · 23 December 2026')
p(f'**Across 3,495,009 recorded calls,** the final hand-written routine’s **thread cycles per call were {change("windows_cycles")}** '
  f'and **measured core energy was {change("core_nj")}** compared with GCC -O3 using the same ESI calling convention. '
  f'Elapsed time was {change("ns")}. For the 157 successful pickups alone, thread cycles were {change("windows_cycles","taken")} '
  f'and core energy was {change("core_nj","taken")}.')
p(f'The copy fits the existing **422-byte** slot exactly. It saves {size(g)-size(f):,} bytes ({100*(1-size(f)/size(g)):.1f}%) '
  f'against GCC -O3 ESI and {size("esi_sz")-size(f)} against GCC -Oz ESI. The smallest of all eight game-compatible C builds, Clang -Oz, '
  f'uses {size("clang_sz")} bytes. No version adds a table. The shipped Windows and Apple Silicon code stays unchanged.')
p('The main figures below use the 40-round run on the final copy. A [separate 20-round test](#separate-20-round-test) used a different order. '
  'Both were run after the last change to the code. The 20-round test ran first. The [initial comparison](RESULTS.md) '
  'and [two controlled experiments](EXPERIMENTS.md) retain their own data. No windows were pooled. '
  'The comparisons reuse the same recordings on the same CPU. They test repeatability on this host. Results for new playthroughs or other processors may differ.')
p('## Where the bytes went')
p('GCC showed that the common distance rejection needs no saved integer registers. The new code reads two XY pairs, performs packed single-precision arithmetic, '
  'moves the squared Y lane with PSHUFD and adds it to squared X. A distant object falls through to RET after nine instructions. '
  'Only close objects need Z, register saves, the ordered item search and the shared refill logic.')
with open('mechanism_paired.csv',newline='') as stream:
    savings={r['metric']:-float(r['median_percent']) for r in csv.DictReader(stream)
             if r['work']=='routes' and r['name']=='defer_return' and r['baseline']=='eager_return'}
p(f'In the [controlled comparison](EXPERIMENTS.md), keeping the same packed XY arithmetic and fall-through return while deferring register saves and the base load '
  f'cut thread cycles by {savings["windows_cycles"]:.1f}% and core energy by {savings["core_nj"]:.1f}% on the recording. '
  'The common miss also avoids restoring those registers. That was the largest gain over the original design.')
p('The 419-byte candidate left three unused bytes. Two let us store the timer value 88 directly. One restores a conditional increment, avoiding the item counter write when bit 4 is clear. '
  'The private refill logic, 104-byte pickup table, message layout, sound routine, save format and seven-register contract are unchanged from the 419-byte test. '
  'The final version requires SSE2. The [422-byte SSE alternative](sse-body.hex) retains the release CPU requirement.')
p('[Literal distance test](xy-nine.hex) · [Search](collect-front.hex) · [Timer](both.hex) · [Counter and branch bytes](holdout.hex) · '
  '[Final updates](collect-end.hex) · [Disassembly](balanced.disasm.txt) · [GCC disassembly](esi_sp.disasm.txt)')
p('## Size and executed instructions')
table(['Routine','Bytes','Static insns','Fixups','Miss insns','Full replay','Successful','All types'],
      [[names[n],size(n),size(n,'static_game'),size(n,'body_fixups'),size(n,'miss_game'),
       *[f'{ins(n,w):,}' for w in ('routes','taken','items')]] for n in ['astra',f,'fast','nine','sse',*compilers]])
p(f'The 422-byte SSE2 version executes {ins(g)-ins(f):,} fewer instructions than GCC -O3 ESI ({100*(1-ins(f)/ins(g)):.2f}%) '
  f'and {ins("astra")-ins(f):,} fewer than the original ({100*(1-ins(f)/ins("astra")):.2f}%). '
  f'The changes to the 419-byte version save a further {ins("nine")-ins(f)} instructions over the recording. '
  'The static count includes private logic and any necessary entry or sound bridge. Fixups are absolute address fields inside the body. '
  'The existing 44-byte sound routine is excluded from static size and included in executed totals when called.')
p('All 316 nearby calls, 250 generated collections and 160 spread-out misses were single-stepped per method. '
  'We reconstructed the full count using the verified fixed miss path for all 3,494,693 distant objects. '
  'The instruction counts exclude the driver. Timed batches and energy readings include the common driver, input restoration and calls. '
  '[Sizes](holdout_sizes.csv) · [Traces](holdout_instructions.csv) · [Dynamic totals](holdout_dynamic.csv) · [Per-type counts](holdout_items.csv)')
p('## Measured costs')
head=['Method','Samples','Insns/call','Thread cycles','Est. clocks','ns','Core nJ','Package nJ']
table(head,[timing('routes',n) for n in ['astra',f,'nine','fast','sse',*compilers,'blank']])
p('Each number is a median per call on the complete recording. The empty driver calls a bare return and shows the cost of common work. '
  'These costs can overlap with the routine. Subtracting the empty row cannot isolate the latency or energy of a single pickup.')
p('### Choosing a copy')
p(f'Compared with the 421-byte copy, the 422-byte SSE2 copy changed recorded thread cycles by {delta("windows_cycles",b="fast"):+.2f}% '
  f'and core energy by {delta("core_nj",b="fast"):+.2f}%. For the 157 actual collections the corresponding changes were '
  f'{delta("windows_cycles","taken","fast"):+.2f}% and {delta("core_nj","taken","fast"):+.2f}%. '
  'The full recording is 99.991% distance rejections. The collection test gives each successful event the same weight while excluding misses. '
  'The 419-byte copy is the smallest playable version. The SSE-only copy is the choice for machines matching the original minimum CPU requirement.')
p('## Paired comparisons')
p('Each cell gives the median percentage change for the final copy relative to the named control, paired within rounds. '
  'Negative values favour the final copy. Brackets give two-sided order-statistic intervals with at least 95% nominal coverage under independent rounds. '
  'Differences between displayed medians can differ from the paired estimates. The intervals describe variation on this run. Shared noise and multiple comparisons limit inference.')
for base in [g,'esi_sz','astra','fast','nine']:
    p('### Compared with '+names[base])
    table(['Workload','Thread cycles','Elapsed time','Core energy','Package energy','Lower cycles','Lower core energy'],
          [[label,*[interval(w,base,k) for k in ('windows_cycles','ns','core_nj','package_nj')],
            score(w,base,'windows_cycles'),score(w,base,'core_nj')] for w,label in works.items()])
p('### Check the strongest compiler result in each workload')
p('The next table independently chooses the lowest measured median for each metric among all eight C builds with the required register preservation. '
  'This is a descriptive comparison. It can select different compilers for speed and energy. '
  'We held the [previous C implementation](pickup.c), compiler options and kernel bytes fixed. Rewriting the C source to incorporate the new hand optimisations could change the comparison.')
rr=[]
for w,label in works.items():
    tc=min(compilers,key=lambda n:metric(n,'windows_cycles',w))
    ec=min(compilers,key=lambda n:metric(n,'core_nj',w))
    rr.append([label,names[tc],f'{metric(tc,"windows_cycles",w):.3f}',f'{metric(f,"windows_cycles",w):.3f}',
               names[ec],f'{metric(ec,"core_nj",w):.2f}',f'{metric(f,"core_nj",w):.2f}'])
table(['Workload','C cycle leader','C cycles','Astra cycles','C energy leader','C core nJ','Astra core nJ'],rr,2)
p('### How much could a player notice?')
def scaled(n,k):return (metric(n,k)-metric(f,k))*3495009/1e6
p('At the observed batch rates, the estimated savings for the 32,014-tick recording are '
  f'{scaled(g,"ns"):.3f} ms and {scaled(g,"core_nj"):.2f} mJ of core energy compared with GCC -O3 ESI, '
  f'or {scaled("astra","ns"):.3f} ms and {scaled("astra","core_nj"):.2f} mJ compared with the original. '
  'The experiment measures pickup throughput. It does not measure changes to frame rate, total game energy or battery life.')
p('## Separate 20-round test')
p(f'A fresh process ran the repeat schedule with seed 0x6ab21473. It retained {short["accepted"]:,} of 2,000 scheduled windows, '
  f'rejected {short["rejected"]:,} attempts and left {short["missing"]} missing. The accepted windows covered {short["calls"]:,} calls. '
  'The identical executable then ran the 40-round schedule in another process. Both schedules matched their counterparts from the initial comparison, with the alignment duplicate replaced by the final routine.')
for b in [g,'esi_sz','astra']:
    p('### 20 rounds against '+names[b])
    table(['Workload','Thread cycles','Elapsed time','Core energy','Package energy','Lower cycles','Lower core energy'],
          [[label,*[interval(w,b,k,other) for k in ('windows_cycles','ns','core_nj','package_nj')],
            score(w,b,'windows_cycles',other),score(w,b,'core_nj',other)] for w,label in works.items()])
for r in rows('','holdout'):
    if r['ok']=='0' and r['attempt']=='5':
        p(f'Missing after five attempts in round {1+int(r["round"])} of this run was {names[r["name"]]} ({r["abi"]}) on {works[r["work"]].lower()}.')
p('[20-round raw windows](holdout.csv) · [Sampling](holdout_sampling.json) · [Medians](holdout_summary.csv) · [Paired results](holdout_paired.csv)')
p('## Does background activity change the comparison?')
p('The primary estimates above keep every accepted pair. We also checked each complete 20-round rotation and applied stricter filters to both sides of each pair. '
  'Quiet windows require at least 99% scheduling and less than 5% measured activity on the other logical processor. '
  'Matched frequency additionally limits the higher observed frequency to 101% of the lower one. These checks use a subset of the same observations. '
  'The remaining number of pairs is shown for each row. With fewer than six pairs we show only the median.')
with open('sensitivity.csv',newline='') as stream:
    sense={(r['dataset'],r['rotation'],r['subset'],r['work'],r['baseline'],r['metric']):r for r in csv.DictReader(stream)}
def filtered(row):
    if not row['median_percent']:return '—'
    value=f'{float(row["median_percent"]):+.2f}%'
    if not row['lower_percent']:return value
    return value+f' [{float(row["lower_percent"]):+.2f}, {float(row["upper_percent"]):+.2f}]'
for w in ('routes','taken'):
    p('### '+works[w]+' against GCC -O3 ESI')
    entries=[]
    for label,group,section,mask in [
        ('40 rounds, first 20','final40','first','all'),('40 rounds, second 20','final40','second','all'),
        ('40 rounds, quiet','final40','full','quiet'),('40 rounds, quiet and matched','final40','full','quiet_and_matched'),
        ('Separate 20, quiet','holdout','full','quiet'),('Separate 20, quiet and matched','holdout','full','quiet_and_matched')]:
        subset=[sense[group,section,mask,w,g,k] for k in ('windows_cycles','ns','core_nj','package_nj')]
        entries.append([label,subset[0]['pairs'],*[filtered(x) for x in subset]])
    table(['Selection','Pairs','Thread cycles','Elapsed time','Core energy','Package energy'],entries)
p('[All sensitivity results](sensitivity.csv) · [Calculation](sensitivity.py)')
p('## Verification')
actual=js('standalone')[f]
audit=js('game_audit')[f]
p(f'The separate playable copy, **{actual["file"]}**, is {actual["size"]:,} bytes. Only the 422-byte slot and eight relocation words may differ. '
  f'It has {audit["code_bytes"]:,} active machine-code bytes, {audit["instructions"]:,} instructions, {audit["branches"]:,} direct branches and calls, '
  f'{audit["code_fixups"]} code fixups and {actual["base_relocations"]-audit["code_fixups"]:,} asset fixups. '
  'Its SHA-256 is `'+actual['sha256']+'`.')
p('Both the executable and the test harness matched all 32,014 state, audio and rendered frames against the existing reference hashes. '
  'The game passed the standalone self-test, save and quickload checks, menu, weapons, Nightmare respawn, intermission, sound and hidden window tests. '
  'The separate validation harness checked all 3,495,009 replay snapshots and 274,432 additional cases, including high-word aliases. '
  'All seven register sentinels survived. The final benchmark version differs from the successful 24-round test version only in the literal relative displacement to the same sound routine.')
p('[Standalone checks](standalone-balanced.log) · [Snapshot validation](holdout_validation.log) · [Frame hashes](holdout_pixels.json) · '
  '[Code fingerprints](holdout_identity.json) · [Harness audit](holdout_audit.log) · [Game audit](game_audit.json)')
p('## Measurement record')
p(f'The 40-round process used the main schedule (seed 0x3afe2b70) with the alignment duplicate replaced by this 422-byte SSE2 routine. '
  'Every method occupied each position twice per workload. Every possible distinct predecessor pair occurred twice within rounds. '
  f'The run retained {stats["accepted"]:,} of 4,000 scheduled windows, rejected {stats["rejected"]:,} attempts and left {stats["missing"]} missing. '
  f'Accepted windows contained {stats["calls"]:,} calls with median duration {1000*stats["seconds"][2]:.0f} ms. '
  'No values are imputed. The paired tables use rounds in which both methods passed the same gates.')
for r in rows(''):
    if r['ok']=='0' and r['attempt']=='5':
        p(f'Missing after five attempts in round {1+int(r["round"])} was {names[r["name"]]} ({r["abi"]}) on {works[r["work"]].lower()}.')
p(f'The measuring thread ran on logical processor 12. Windows thread cycles tracked a {stats["tsc_mhz"][2]/1000:.2f} GHz reference. '
  f'The median observed core frequency was {stats["mhz"][2]/1000:.2f} GHz. Estimated active clocks use frequency, scheduled fraction and elapsed time. '
  'The machine did not expose direct per-thread hardware cycle counts. Windows EMI reported energy for physical core 6 and the entire CPU package. '
  'Both domains include background activity. Package energy includes core energy. The six direct fastcall tests use different caller obligations and are kept separate.')
p('[Reproduction steps and filters](README.md) · [Raw windows](final40.csv) · [Sample quality](final40_sampling.json) · [Medians and quartiles](final40_summary.csv) · [All comparisons](final40_paired.csv)')
p('## All five workloads')
for w,label in works.items():
    p(f'### {label} ({stats["nominal_set_sizes"][w]:,} calls per pass)')
    if w!='routes':
        table(head,[timing(w,n) for n in ['astra',f,'nine','fast','sse',*compilers,'blank']])
    else:p('The game-compatible results appear in [measured costs](#measured-costs).')
    p('Direct fastcall controls')
    table(head,[timing(w,n,'direct') for n in compilers if (w,n,'direct') in data])
Path('FOLLOWUP.md').write_text('\n'.join(out),encoding='utf-8')
print('Wrote FOLLOWUP.md using only the final comparison windows.')
