# SPDX-License-Identifier: GPL-2.0-or-later
"""Rebuild the standalone game with no tool search path, labels or existing executable."""
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

from .image import require
from .mac import BUILD, EXE, MAC, ROOT


def check_rebuild():
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        work = Path(tmp)
        (work/'mac/text').mkdir(parents=True)
        (work/'build/data').mkdir(parents=True)
        shutil.copyfile(ROOT/'build_mac.py', work/'build_mac.py')
        shutil.copyfile(BUILD/'data/assets.bin', work/'build/data/assets.bin')
        parts = ['header.hex', 'constants.hex', 'imports.hex', 'fixups.hex', 'signature.hex']
        for source in [*(MAC/name for name in parts), *(MAC/'text').glob('*.hex')]:
            lines = source.read_text(encoding='ascii').splitlines()
            stripped = '\n'.join(line.partition('#')[0] for line in lines)
            (work/source.relative_to(ROOT)).write_text(stripped, encoding='ascii')

        def run(*command, **kwargs):
            return subprocess.run(command, cwd=work, timeout=15, capture_output=True,
                                  env={**os.environ, 'PATH': ''}, **kwargs)

        def rebuild():
            proc = run(sys.executable, '-I', '-S', 'build_mac.py', '--standalone')
            require(proc.returncode == 0, proc.stderr.decode(errors='replace'))

        rebuild()
        game = work/'build/DOOM'
        require(game.read_bytes() == EXE.read_bytes(), 'Stripped build differs')
        print('Comment-free, isolated rebuild is byte-identical')
        if sys.platform != 'darwin':
            return

        # Only touch the scratch copy. The MOVZ immediate occupies bits 5 to 20.
        start = work/'mac/text/03-init.hex'
        start.write_text(start.read_text().replace('800c8052 600a01b9', '60098052 600a01b9'))
        rebuild()
        require(run(game, '-selftest').returncode == 4, 'Spawn check missed edited health')
        data = struct.pack('<4sIIII', b'IDMO', 1, 2, 0x40000000, 0)
        result = run(game, '-stream', input=data, check=True)
        require(struct.unpack_from('<i', result.stdout, 7*4)[0] == 75, 'Health edit had no effect')
        print('Two changed instruction bytes started a temporary game at 75 HP')


if __name__ == '__main__':
    check_rebuild()
