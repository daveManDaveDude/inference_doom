# SPDX-License-Identifier: GPL-2.0-or-later
"""Make local playable copies and check the entire byte difference.
Original checks.image validates the release. In the isolated copies the
only replacements are the pickup slot and its eight relocation words.
"""
from pathlib import Path
import sys,os,json,hashlib,struct
import manual
here=Path(__file__).resolve().parent
os.chdir(here)
sys.path.insert(0,str(here.parent.parent))
from checks import image,play,compat,verify

def digest(b):return hashlib.sha256(b).hexdigest()
# File offsets 0x831f40..4f, in RVA page 0x2000.
ORIGINAL=bytes.fromhex('d532 fb32 0e33 1733 2033 4033 0834 1c34')
NEW={
    'fast': (bytes.fromhex('db32 f332 0533 1533 1e33 2a33 5733 0334'),bytes.fromhex('00')),
    'nine': (bytes.fromhex('db32 f132 0333 1333 1c33 2833 5533 0134'),bytes.fromhex('000000')),
    'sse': (bytes.fromhex('df32 f732 0533 1633 1f33 2933 5833 0434'),b''),
    'balanced': (bytes.fromhex('db32 f132 0333 1333 1c33 2833 5533 0134'),b''),
}
def check_call(va,b):
    return [j for j in range(len(b)-4) if b[j]==0xe8 and
            va+j+5+struct.unpack_from('<i',b,j+1)[0]==0x4031f5]
def make(which):
    assert which in NEW
    original=image.EXE.read_bytes()
    assert digest(original)==image.EXE_SHA256
    assert original[0x831f40:0x831f50]==ORIGINAL and original.count(ORIGINAL)==1
    va,fields,body=manual.candidates('standalone')[which]
    assert va==0x4022d3 and len(fields)==8
    call,=check_call(va,body)
    for name in [which]+(['aligned'] if which=='fast' else []):
        test_va,test_fields,b=manual.candidates('holdout' if which=='balanced' else 'final')[name]
        assert check_call(test_va,b)==[call] and fields==test_fields
        assert b[:call+1]==body[:call+1] and b[call+5:]==body[call+5:]
    fixes,padding=NEW[which]
    assert len(body)+len(padding)==422 and len(fixes)==16
    assert [w-0x32d3 for w, in struct.iter_unpack('<H',fixes)]==fields
    out=here/('DOOM-'+which+'.exe')
    assert out.resolve().parent==here and not out.is_symlink() and not (out.exists() and out.samefile(image.EXE))
    out.write_bytes(original[:0x16d3]+body+padding+original[0x1879:0x831f40]+fixes+original[0x831f50:])
    new=out.read_bytes()
    assert len(new)==len(original) and image.check_layout(new)==image.check_layout(original)
    assert new[:0x16d3]==original[:0x16d3] and new[0x16d3:0x1879]==body+padding
    assert new[0x1879:0x831f40]==original[0x1879:0x831f40] and new[0x831f50:]==original[0x831f50:]
    _,entry,sec=image.check_layout(new)
    size,_,_,start,_=sec[b'.reloc']
    old=image.relocations(original,start,size)
    changes=image.relocations(new,start,size)
    replaced={r for r in old if 0x22d3<=r<0x2479}
    assert len(replaced)==8 and changes==(old-replaced)|{0x22d3+x for x in fields}
    assert len(old)==len(changes)==51239
    assert new[0x2120:0x2125]==bytes.fromhex('e8aef5ffff')
    assert digest(image.EXE.read_bytes())==image.EXE_SHA256
    return dict(file=out.name,sha256=digest(new),size=len(new),pickup_bytes=len(body),
           padding=len(padding),machine_code_bytes=15680-len(padding),entry_rva=entry,
           pickup_sha256=digest(body),base_relocations=len(changes),pickup_relocations=len(fields),
           pickup_fixup_file_offset=0x831f40,relative_sound_call=call)
def main():
    print('First, verify the unmodified v2.2.0 baseline and its literal sources.')
    image.check_image()
    records={n:make(n) for n in NEW}
    print(json.dumps(records,indent=2),flush=True)
    Path('standalone.json').write_text(json.dumps(records,indent=2)+'\n')
    if len(sys.argv)==1:return
    which=sys.argv.pop(1)
    root=here/('test-'+which)
    root.mkdir(exist_ok=True)
    assert root.resolve().parent==here
    os.chdir(root)
    # The image checker reads the release file. All execution, save,
    # rendering and audio tests below use the selected copy.
    play.EXE=verify.EXE=here/records[which]['file']
    play.BUILD=verify.BUILD=compat.BUILD=root
    print('Running',play.EXE,'against the original behavioural references.',flush=True)
    verify.main()
    assert digest(image.EXE.read_bytes())==image.EXE_SHA256
    assert digest(play.EXE.read_bytes())==records[which]['sha256']
    print('Passed on',play.EXE.name,'with unchanged reference data and release binary.')
if __name__=='__main__':main()
