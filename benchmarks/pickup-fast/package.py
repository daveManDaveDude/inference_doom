"""Make a source and results archive. No game assets or EXE files."""
import hashlib,zipfile,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
members="""
README.md RESULTS.md recheck.py
pickup.c layout.h common.h cases.h game.S capture.c trace.c validate.c registers.S step.S
bench.c meter.h sample.h build.py routes.py audit.py identity.py analyse.py report.py items.py check_results.py package.py
manual.py standalone.py audit_standalone.py
controls.py experiment_report.py mechanism.c mechanism.hex collect-front.hex collect-end.hex counted.hex
EXPERIMENTS.md mechanism.json mechanism.csv mechanism_summary.csv mechanism_paired.csv mechanism_identity.json mechanism_pixels.json
mechanism_sizes.csv mechanism_instructions.csv mechanism_validation.log mechanism_trace.log mechanism_audit.log
collect.csv collect_summary.csv collect_paired.csv
holdout.py holdout_report.py FOLLOWUP.md balanced.disasm.txt both.hex holdout.hex
holdout.csv holdout_summary.csv holdout_paired.csv holdout_items.csv holdout_dynamic.csv
final40.csv final40_summary.csv final40_paired.csv final40_dynamic.csv final40_sampling.json
sensitivity.py sensitivity.csv
holdout_sampling.json holdout_instructions.csv holdout_sizes.csv holdout_identity.json holdout_variants.json
holdout_pixels.json holdout_validation.log holdout_trace.log holdout_audit.log standalone-balanced.log
final.hex standalone.hex xy.hex xy-nine.hex body.hex sse-body.hex finish.hex
fast.disasm.txt nine.disasm.txt sse.disasm.txt aligned.disasm.txt astra.disasm.txt esi_sp.disasm.txt esi_sz.disasm.txt
identity.json variants.json routes.json pixels.json sampling.json standalone.json game_audit.json
confirmed.csv sizes.csv instructions.csv dynamic.csv items.csv paired.csv summary.csv
repeat.csv repeat_summary.csv repeat_paired.csv repeat_sampling.json repeat_dynamic.csv
validation.log replay.log pixels.log trace.log audit.log standalone-fast.log standalone-nine.log standalone-sse.log
""".split()
files={n:Path(n).read_bytes() for n in members}
for n in ('COPYING.md','NOTICE.md'):
    f=Path(n) if Path(n).exists() else Path('../..')/n
    files[n]=f.read_bytes()
def sha(x):return hashlib.sha256(x).hexdigest()
def add(z,name,b):
    info=zipfile.ZipInfo('pickup-fast/'+name,(2026,12,23,0,0,0))
    info.compress_type=zipfile.ZIP_DEFLATED
    z.writestr(info,b)
out=Path('../pickup-fast-kit.zip')
sums=''.join(sha(b)+'  '+n+'\n' for n,b in files.items())
with zipfile.ZipFile(out,'w') as z:
    for n,b in files.items():add(z,n,b)
    add(z,'SHA256SUMS',sums.encode('ascii'))
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    assert len(z.namelist())==len(files)+1
    assert all(z.read('pickup-fast/'+n)==b for n,b in files.items())
print(out.name,out.stat().st_size,'bytes',len(files)+1,'entries',sha(out.read_bytes()))
