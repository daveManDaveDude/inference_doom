# SPDX-License-Identifier: GPL-2.0-or-later
"""Reproduce the reported tables from source and CSVs, in a temporary copy."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,os,shutil,subprocess,sys
here=Path(__file__).resolve().parent
manifest=here/'SHA256SUMS'
if not manifest.is_file():raise SystemExit('Run recheck.py in the extracted source and readings kit.')
def logical_bytes(path):return path.read_bytes().replace(b'\r\n',b'\n')
if __name__=='__main__':
    env=os.environ.copy()
    env['PYTHONUTF8']='1'
    with TemporaryDirectory(prefix='pickup-data-') as tmp:
        dest=Path(tmp)
        entries=set()
        for line in manifest.read_text(encoding='ascii').splitlines():
            digest,filename=line.split('  ',1)
            assert Path(filename).name==filename and filename not in entries
            src=here/filename
            assert src.is_file() and not src.is_symlink()
            assert hashlib.sha256(src.read_bytes()).hexdigest()==digest,'Changed file '+filename
            entries.add(filename)
            shutil.copyfile(src,dest/filename)
        print('Verified all',len(entries),'file digests.',flush=True)
        def run(*args):
            r=subprocess.run([sys.executable,'-B',*args],cwd=dest,env=env,
                              text=True,encoding='utf-8',stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            if r.returncode:print(r.stdout)
            r.check_returncode()
        products=['RESULTS.md','EXPERIMENTS.md','FOLLOWUP.md','items.csv','holdout_items.csv','sensitivity.csv']
        for prefix in ['','repeat_','holdout_','final40_']:
            products.extend(prefix+f for f in ('summary.csv','paired.csv','dynamic.csv','sampling.json'))
        for study in ('mechanism','collect'):
            products.extend(study+'_'+f for f in ('summary.csv','paired.csv'))
        for name in products:
            assert name in entries
            (dest/name).unlink()
        run('analyse.py')
        run('analyse.py','repeat.csv','repeat_')
        run('analyse.py','holdout.csv','holdout_')
        run('analyse.py','final40.csv','final40_')
        run('items.py')
        run('items.py','holdout')
        run('controls.py','analyse')
        run('sensitivity.py')
        for args in ([],['repeat_'],['holdout_'],['final40_']):
            run('check_results.py',*args)
        run('experiment_report.py')
        run('holdout_report.py')
        run('report.py')
        for n in products:
            assert logical_bytes(dest/n)==logical_bytes(here/n),'Different output '+n
        print('Reproduced',len(products),'tables and reports and independently checked all four 20-method runs.')
        print('All checks passed. Original files are unchanged.')
