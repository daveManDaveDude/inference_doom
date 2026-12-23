"""Make a local source and results archive, with no game assets or executable code."""
import hashlib,zipfile,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
members="""
README.md RESULTS.md
pickup.c layout.h common.h cases.h game.S capture.c trace.c validate.c registers.S step.S
bench.c meter.h sample.h build.py routes.py audit.py identity.py analyse.py report.py items.py check_results.py package.py
identity.json variants.json routes.json pixels.json sampling.json
confirmed.csv sizes.csv instructions.csv dynamic.csv items.csv paired.csv summary.csv
validation.log replay.log pixels.log trace.log
""".split()
files={n:Path(n).read_bytes() for n in members}
for n in ('COPYING.md','NOTICE.md'):
    f=Path(n) if Path(n).exists() else Path('../..')/n
    files[n]=f.read_bytes()
def sha(x):return hashlib.sha256(x).hexdigest()
def add(z,name,b):
    info=zipfile.ZipInfo('pickup-bench/'+name,(2026,12,23,0,0,0))
    info.compress_type=zipfile.ZIP_DEFLATED
    z.writestr(info,b)
out=Path('../pickup-bench-kit.zip')
sums=''.join(sha(b)+'  '+n+'\n' for n,b in files.items())
with zipfile.ZipFile(out,'w') as z:
    for n,b in files.items():add(z,n,b)
    add(z,'SHA256SUMS',sums.encode('ascii'))
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    assert len(z.namelist())==len(files)+1
    assert all(z.read('pickup-bench/'+n)==b for n,b in files.items())
print(out.name,out.stat().st_size,'bytes',len(files)+1,'entries',sha(out.read_bytes()))
