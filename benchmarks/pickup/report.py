"""Build the readable tables from the analysed meter windows."""
from analyse import read,write,Path,json,sizes,works,metrics
from items import table
import sys
prefix=sys.argv[1] if len(sys.argv)>1 else ''
def results(tag):
    return read(prefix+tag+'.csv')
def bykey(rows):return {(r['work'],r['name'],r['abi']):r for r in rows}
summary=bykey(results('summary'))
dynamic=bykey(results('dynamic'))
pairs={(r['work'],r['name'],r['abi'],r['metric']):r for r in results('paired')}
sampling=json.loads(Path(prefix+'sampling.json').read_text())
names={'astra':'Astra','gcc_sz':'GCC -Oz','gcc_sp':'GCC -O3','clang_sz':'Clang -Oz',
       'clang_sp':'Clang -O3','msvc_sz':'MSVC /O1','msvc_sp':'MSVC /O2',
       'esi_sz':'GCC -Oz (ESI)','esi_sp':'GCC -O3 (ESI)','blank':'Empty call'}
descriptions={
    'routes':('Full replay','The actual call order across all three recordings. A total of 3,494,693 checks failed the first comparison. Only 316 passed it and 157 collected an item.'),
    'taken':('Successful gameplay pickups','Only the 157 actual collections. Each call starts from its recorded 504-byte input.'),
    'items':('All 25 items','Ten passes through the item table, with each of the five skills appearing twice. The second pass for each skill uses dropped clips and shotguns. All 250 calls succeed. A sequence starts at 40 health and carries inventory forward for 25 pickups.'),
    'near':('Nearby gameplay attempts','All 316 checks that passed the first comparison, including 159 rejections. Each starts from a recorded snapshot.'),
    'miss':('Repeated distance misses','A real sweep of 205 unique objects beginning at call 1,636,858, using one-based indexing. The loop can reuse the same state because all calls reject and leave every byte unchanged.')}
def value(w,n,k,abi='game'):
    return float(summary[w,n,abi][k])
def pcent(w,n,k,abi='game'):
    row=pairs[w,n,abi,k]
    return ' '.join([f"{float(row['median_percent']):+.1f}%",f"[{float(row['lower_percent']):+.1f}, {float(row['upper_percent']):+.1f}]"])
def change(w,n,k):
    return float(pairs[w,n,'game',k]['median_percent'])
def num(x):return f'{x:,}'
def instr(w,n,abi='game'):
    return int(dynamic[w,n,abi]['total'])
def best(w,k):
    return min(sizes,key=lambda n:value(w,n,k))
def line(*fields):return '| '+' | '.join(map(str,fields))+' |'
def heading(*fields):
    return [line(*fields),line('---',*['---:']*(len(fields)-1))]
def block_title(w):return f"{descriptions[w][0]} ({works[w]:,} calls)"
def costs(w,variants,abi='game'):
    out=heading('Build','Instructions / call','Windows cycles','Est. clocks','ns','Core nJ','Package nJ')
    for n in variants:
        r=summary[w,n,abi]
        out.append(line(names[n],f"{float(r['instructions']):.3f}",*[f"{float(r[k]):.2f}" for k in metrics]))
    return out
def paired(w,variants):
    out=heading('C build','Windows cycles vs Astra','Core nJ vs Astra')
    for n in variants:out.append(line(names[n],pcent(w,n,'windows_cycles'),pcent(w,n,'core_nj')))
    return out
def game(w,n):return (w,n,'game') in summary
def competitors(w):return [n for n in sizes if game(w,n)]
def emit():
    write('items.csv',table)
    stage=sampling['rounds']
    s=sampling
    asm=sizes['astra']['game_bytes']
    small=min((n for n in sizes if n!='astra'),key=lambda n:sizes[n]['game_bytes'])
    smalln=sizes[small]['game_bytes']
    fast=best('routes','windows_cycles')
    cheap=best('routes','core_nj')
    winner=best('items','windows_cycles')
    lines=[
        '# How small, fast and energy-efficient is one pickup check?',
        '',
        'Inference DOOM v2.2.0 on Windows x86 · AMD Ryzen 7 8700F · 23 December 2026',
        '',
        f"**Astra used {asm} bytes.** The smallest game-compatible C version, {names[small]}, used {smalln} bytes. Astra saved {smalln-asm} bytes ({100*(1-asm/smalln):.1f}%) at the same interface. Even with the entry adapter removed, the smallest compiler body was {sizes[small]['body_bytes']} bytes. Both read the same 104-byte table.",
        '',
        f"**{names[fast]} used the fewest Windows cycles on the full replay.** The path counts give {instr('routes',fast):,} executed instructions against Astra’s {instr('routes','astra'):,}. The measured thread cycles per check were {value('routes',fast,'windows_cycles'):.2f} against {value('routes','astra','windows_cycles'):.2f}. The lowest median core energy came from {names[cheap]} at {value('routes',cheap,'core_nj'):.2f} nJ per check against Astra’s {value('routes','astra','core_nj'):.2f} nJ, a {abs(change('routes',cheap,'core_nj')):.1f}% paired reduction.",
        '',
        f"The comparison includes the same replay loop and state setup on each side. An empty call through that driver measured {value('routes','blank','windows_cycles'):.2f} thread cycles and {value('routes','blank','core_nj'):.2f} nJ per check. Subtracting the empty loop can understate the cost of a fast routine because the processor overlaps work.",
        '',
        f"**The workload matters.** Only {100*316/3495009:.4f}% of checks passed the distance test. The cycle advantage for {names[fast]} was {abs(change('routes',fast,'windows_cycles')):.1f}% across the full replay and {abs(change('taken',fast,'windows_cycles')):.1f}% on the 157 actual collections. The recordings collected {sum(bool(r['route_collections']) for r in table)} of the 25 types. When every type was collected equally often, {names[winner]} had the lowest median cycle count.",
        '',
        f"**Practical scale.** The recordings averaged {works['routes']/32014:.1f} checks per simulation tick. Multiplying the measured per-check time difference by this count gives about {(value('routes','astra','ns')-value('routes',fast,'ns'))*works['routes']/32014/1000:.2f} µs per tick, or {(value('routes','astra','ns')-value('routes',fast,'ns'))*works['routes']/1e6:.1f} ms across all 32,014 ticks. This scales the batch results for context. The actual game interleaves many other tasks.",
        '',
        'I would keep Astra for a tight code budget. For throughput, the most useful lesson is where the routine saves registers. GCC checked the distance first and could return before doing that work. The ESI builds also use different tuning and code placement, so this experiment cannot assign the entire speed difference to one instruction.',
        '',
        '## What was verified',
        '',
        'Every C build and the original matched all three reference recordings over **32,014 frames**. Each run compared player state, 10,084,410 mono samples and 8,195,584,000 BGRA bytes. All game-compatible builds also passed the seven-register checks and the 504-byte per-call comparisons on 3,495,009 recorded calls, 250 all-item calls and 143,360 additional edge cases. [Route hashes](pixels.json) · [Validation log](validation.log) · [Method and rebuild instructions](README.md)',
        '',
        '## Code and instructions',
        '',
        'Body bytes include refill and internal alignment. The game column adds the entry and sound bridges where needed. Static counts include those bridges. All builds share 104 bytes of item data and the 44-byte sound queue. Their bytes are excluded below. Executed counts include the sound queue whenever invoked. Each fixup identifies one absolute address field in a body.',
        '',
        *heading('Build','Body bytes','Game bytes','Static instructions','Fixups','Replay executed','157 collected','250 all-item')]
    for n in competitors('routes'):
        z=sizes[n]
        lines.append(line(names[n],num(z['body_bytes']),num(z['game_bytes']),z['static_game'],z['body_fixups'],
                          num(instr('routes',n)),num(instr('taken',n)),num(instr('items',n))))
    lines+=['',
        'Astra executes 13 instructions on a distance miss, including the initial register save, a base load and the matching restore. The GCC ESI builds take 10 and save registers only on closer calls. The ordinary GCC and Clang builds take 10 in the function plus 5 in the game adapter. MSVC takes 15 plus 5.',
        '',
        'The totals use the one verified instruction path for each of 3,494,693 distance misses, plus native single-stepping of every closer call. A separate pass measured the counters without tracing. [Counting method](README.md#verification-and-counts) · [Routine fingerprints](identity.json)',
        '',
        'Clang -O3 expands the ordered scan into separate comparisons. The very first entry, a health bonus, takes 72 instructions in Astra and 77 in Clang. For the final entry, a backpack, the ten-case averages are 314 and 209.6. [All 25 items](items.csv) · [Instruction trace](instructions.csv) · [Code sizes](sizes.csv)',
        '',
        '## Throughput and energy',
        '',
        f"Each row reports medians from {stage} scheduled rounds. The run retained {s['accepted']:,} windows and rejected {s['rejected']:,}, with {s['missing']} missing. It measured {s['calls']:,} calls across all configurations and controls. Each window lasted a median {s['seconds'][2]*1000:.0f} ms.",
        '',
        f"Windows thread cycles tracked the {s['tsc_mhz'][2]/1000:.2f} GHz reference clock. The estimated active core clocks account for boost using the observed frequency, a median {s['mhz'][2]/1000:.2f} GHz. This machine exposed no direct per-thread hardware cycle counter. Read the two columns separately.",
        '',
        'Times, cycles and energies include the common loop and any state setup. The empty row runs that same work with a bare return. Instruction counts cover only the routine and callees. Energy readings are per-call averages over a physical core or the whole CPU package. They include background activity and are not additive.',
        '',
        'Within each workload, the second table shows paired percentage changes from Astra and a per-comparison order-statistic interval with at least 95% nominal coverage. Negative means lower. Estimates close to zero can change with alignment, workload or background activity.',
        '']
    for w in descriptions:
        tests=competitors(w)
        lines+=['### '+block_title(w),'',descriptions[w][1],'',*costs(w,tests+['blank']),'',
                *paired(w,[n for n in tests if n!='astra']),'']
    lines+=['## Cost of the calling convention','',
        'The following controls pass the object in ECX and omit the entry adapter. The caller would have to accept normal fastcall register clobbers. The ESI builds above already accept the exact game interface. Each MSVC sound call still includes its two-instruction bridge.','']
    for w in ['routes','taken','items']:
        lines+=['### '+block_title(w),'',*costs(w,[n for n in sizes if (w,n,'direct') in summary],'direct'),'']
    lines+=['## Data and interpretation','',
        'Use [summary.csv](summary.csv) for medians, quartiles and paired differences from the empty call. [paired.csv](paired.csv) has the interval endpoints. [dynamic.csv](dynamic.csv) breaks down body, sound and adapter instructions. [confirmed.csv](confirmed.csv) retains all accepted and rejected windows. [sampling.json](sampling.json) summarises the clocks, power and sampling duration.',
        '',
        'The common loop can overlap work with the tested routine. Subtracting its empty cost gives an incremental throughput estimate, with the largest relative uncertainty for very fast code. The numbers do not predict whole-game frame rate, battery life or performance on Apple Silicon.']
    Path(prefix+'RESULTS.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
if __name__=='__main__':emit()
