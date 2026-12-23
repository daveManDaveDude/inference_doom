# SPDX-License-Identifier: GPL-2.0-or-later
"""Short report for the separate, controlled comparisons."""
from analyse import read as rows
from pathlib import Path
import json

md=[]
def read(stem):return rows(stem+'.csv')
def para(t):md.extend([t,''])
def tab(header,data):
    def row(items):md.append('| '+' | '.join(str(x) for x in items)+' |')
    row(header)
    row(['---']+['---:']*(len(header)-1))
    for r in data:
        assert len(r)==len(header)
        row(r)
    md.append('')
def load(stem):
    global av,pair
    raw=read(stem)
    av={(r['work'],r['name']):r for r in read(stem+'_summary')}
    pair={(r['work'],r['name'],r['baseline'],r['metric']):r for r in read(stem+'_paired')}
    used=sum(r['ok']=='1' for r in raw)
    missing=24*len(av)-used
    para(f'The independent run scheduled 24 rounds. It retained {used:,} windows and rejected {len(raw)-used:,} attempts. '
         f'The number of missing windows was {missing}. [Raw readings]({stem}.csv) · [Medians]({stem}_summary.csv) · [Paired differences]({stem}_paired.csv)')
def delta(w,n,b,k):
    r=pair[w,n,b,k]
    return '{:+.2f}% [{:+.2f}, {:+.2f}]'.format(*(float(r[t+'_percent']) for t in ('median','lower','upper')))
def change_row(title,w,n,b):
    return [title,pair[w,n,b,'windows_cycles']['pairs'],*[delta(w,n,b,k) for k in ('windows_cycles','ns','core_nj')]]
def timing(w,n,label):
    r=av[w,n];return [label,sizes[n]['game_bytes'],r['miss_instructions'],r['samples']]+[
        f"{float(r[k]):.3f}" for k in ('windows_cycles','ns','core_nj','package_nj')]
def statement(w,n,b,k):
    r=pair[w,n,b,k]
    if float(r['lower_percent'])>0:return 'increased'
    if float(r['upper_percent'])<0:return 'decreased'
    return 'showed no clear change'
head=['Change','Pairs','Thread cycles','Elapsed time','Core energy']
columns=['Method','Bytes','Miss insns','Windows','Thread cycles','ns','Core nJ','Package nJ']
sizes={r['name']:r for r in read('mechanism_sizes')}
para('# Which changes made a difference?')
para('These experiments are separate from the [main comparison](RESULTS.md). Both use the same hardware, input bytes, timing engine and rejection limits. The two additional runs were designed after the main candidates had been chosen. Interpret the results as evidence about this machine and code layout. They have no effect on the primary estimates.')
para('The percentages are median changes within a round, followed by two-sided order-statistic intervals with at least 95% nominal coverage. Negative means lower. See [measurement details](README.md#measurement).')
para('## 1. Save registers later or move the return?')
para('The four controlled copies share the first 36 bytes of packed XY arithmetic and comparison from the main candidate. All four fit in 422 bytes. Each preserves the release’s last 376 bytes from the Z check onwards, except for the literal displacement to the same sound routine. Padding on the close path keeps Z at offset 46. These diagnostic routines need nine relocations because they use two absolute player addresses. The playable variants use eight.')
para('**Early** means PUSHAD and the player base load precede the distance calculation. **Deferred** moves both after a miss has already returned. **Jump** sends a miss to the release epilogue or its RET. **Fall through** uses JBE on a close object and puts the miss return immediately after the comparison branch.')
load('mechanism')
distance=[('astra','Original scalar'),('eager_jump','Early, jump'),('eager_return','Early, fall through'),
          ('defer_jump','Deferred, jump'),('defer_return','Deferred, fall through'),
          ('fast','Final 421-byte copy'),('esi_sp','GCC -O3 (ESI)'),('blank','Empty driver')]
contrasts=[('Packed XY, keep early save and jump','eager_jump','astra'),
           ('Defer saves, keep jump','defer_jump','eager_jump'),
           ('Defer saves, keep fall-through exit','defer_return','eager_return'),
           ('Fall through, keep early saves','eager_return','eager_jump'),
           ('Fall through, keep deferred saves','defer_return','defer_jump'),
           ('Finish optimising the close path','fast','defer_return')]
for w,title in [('routes','Recorded calls'),('miss','Repeat the 205 misses')]:
    para('### '+title)
    tab(columns,[[label,'—',1,av[w,n]['samples'],*[f"{float(av[w,n][k]):.3f}" for k in ('windows_cycles','ns','core_nj','package_nj')]]
                 if n=='blank' else timing(w,n,label) for n,label in distance])
    tab(head,[change_row(title,w,n,base) for title,n,base in contrasts])
m=pair['routes','defer_return','eager_return','windows_cycles']
e=pair['routes','defer_return','eager_return','core_nj']
para('With the fall-through exit held fixed, moving the saves changed the median paired thread-cycle count by '
     f'{float(m["median_percent"]):+.1f}% and core energy by {float(e["median_percent"]):+.1f}%. '
     'This contrast includes the base load and the matching restore. The short-branch encoding and addresses also shift when instructions move. '
     'The full replay has very few close objects, so its timing is insensitive to much of the item logic.')
para('## 2. Can three bytes improve successful pickups?')
para('This study uses the 419-byte SSE2 candidate as a baseline. Its timer write uses PUSH 88 and POP to memory. The direct store writes 88 to the same field with one seven-byte instruction. The baseline counts the item using BT and ADC. The conditional version tests bit 4 and increments only when it is set. Both preserve the message, audio and object update order. The table also includes a version with the conditional increment and the 421-byte candidate’s shuffle.')
load('collect')
variants=[('esi_sp','GCC -O3 (ESI)'),('esi_sz','GCC -Oz (ESI)'),('fast','Main 421'),('nine','Main 419'),
          ('store','Direct timer store'),('counted','Conditional count'),('both','Both changes'),('fast_count','Main 421 + conditional count')]
items=[('Direct timer vs main 419','store','nine'),('Conditional count vs main 419','counted','nine'),
       ('Both changes vs main 419','both','nine'),('Both changes vs GCC -O3','both','esi_sp'),
       ('Both changes vs GCC -Oz','both','esi_sz'),('Conditional count vs main 421','fast_count','fast')]
for w,title in [('taken','157 actual collections'),('routes','Full recording'),('items','All 25 types'),('near','Within XY reach'),('miss','Repeated misses')]:
    para('### '+title)
    tab(columns,[timing(w,n,label) for n,label in variants])
    if w in ('taken','routes','items'):tab(head,[change_row(title,w,n,b) for title,n,b in items])
para('For actual collections, using both changes instead of the 419-byte baseline gave the following results. Thread cycles '
     +statement('taken','both','nine','windows_cycles')+' and measured core energy '+statement('taken','both','nine','core_nj')+'. '
     'Every row includes the same input restoration and driver overhead. The primary and exploratory samples remain separate.')
para('The [literal copies](mechanism.hex), [test driver](mechanism.c) and [reproduction script](controls.py) accompany '
     'the [snapshot tests](mechanism_validation.log), [single-step counts](mechanism_trace.log) and [disassembly audit](mechanism_audit.log). '
     'All eight additional controls matched the original [32,014-frame state, audio and pixel hashes](mechanism_pixels.json) in the comparison harness. The fourth playable copy uses both changes and has a [fresh comparison against all eight compiler builds](FOLLOWUP.md).')
Path('EXPERIMENTS.md').write_text('\n'.join(md),encoding='utf-8')
print('Wrote EXPERIMENTS.md.')
