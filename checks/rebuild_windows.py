# SPDX-License-Identifier: GPL-2.0-or-later
"""Rebuild from uncommented literals. Optionally test IDS1 against the original Windows game."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

from engine.layout import H, LOAD, SAVE, W
from .image import EXE, NATIVE, check_image, require
from .play import BUILD, CAPTURE, LOG, ROOT, SAMPLE, STATE, hold, route

BASELINE = 'f684f4fa2395ab91c9c21b44fd5c83ed432989384a99ba21ad3dbf0108a8d56c'


def check_rebuild():
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        work = Path(tmp)
        (work / 'native/text').mkdir(parents=True)
        (work / 'build/data').mkdir(parents=True)
        shutil.copyfile(ROOT / 'build.py', work / 'build.py')
        for name in ('assets.bin', 'icons.bin', 'pointers.bin'):
            shutil.copyfile(BUILD / 'data' / name, work / 'build/data' / name)
        for source in NATIVE.rglob('*.hex'):
            lines = source.read_text(encoding='ascii').splitlines()
            stripped = '\n'.join(line.partition('#')[0] for line in lines)
            (work / source.relative_to(ROOT)).write_text(stripped, encoding='ascii')
        subprocess.run([sys.executable, '-I', '-S', 'build.py'], cwd=work,
                       env={**os.environ, 'PATH': ''}, timeout=15, check=True)
        require((work / 'build/DOOM.exe').read_bytes() == EXE.read_bytes(),
                'Comment-free build differs')
    print('Comment-free, isolated Windows rebuild is byte-identical')


def replay(exe, path, level, skill, commands):
    packet = bytearray(struct.pack('<4sII', b'IDMO', level, skill))
    for mask, turn in commands:
        packet.extend(struct.pack('<Ii', mask | LOG, turn))
    (path / 'controls.bin').write_bytes(packet)
    subprocess.run([exe, '-replay'], cwd=path, timeout=30, check=True)
    return (path / 'capture.bin').read_bytes()


def cross_load(original):
    require(sha256(original.read_bytes()).hexdigest() == BASELINE,
            'Expected the v2.1.0 Windows EXE')
    for name, level, skill, n in [('e1m1', 1, 2, 550), ('secret', 3, 0, 3400),
                                  ('episode', 1, 0, 17000)]:
        commands = route(name)
        # Match checks.compat.saves exactly. Drawing alters the explored lines.
        prefix = [(mask | CAPTURE if i % 100 == 0 else mask, turn)
                  for i, (mask, turn) in enumerate(commands[:n])]
        resume = [(mask | SAMPLE | CAPTURE, turn)
                  for mask, turn in hold(1, LOAD) + commands[n:n+120]]
        results = []
        for writer, reader in [(original, EXE), (EXE, original)]:
            with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
                src, dst = Path(tmp) / 'writer', Path(tmp) / 'reader'
                src.mkdir()
                dst.mkdir()
                before = replay(writer, src, level, skill, prefix + hold(1, SAVE))
                save = src / 'inference-doom.sav'
                shutil.copyfile(save, dst / save.name)
                restored = replay(reader, dst, 4, 8, resume)
                require(len(restored) == 121 * (STATE.size + 630 + W*H*4),
                        f'{name} incomplete playback')
                # SAVE snapshots the preceding tick, then advances simulation.
                # The final prefix tick and SAVE both log state alone.
                require(restored[:STATE.size] == before[-2*STATE.size:-STATE.size],
                        f'{name} did not restore the saved state')
                results.append((save.read_bytes(), restored))
        require(results[0] == results[1], f'{name} cross-load mismatch')
        print(f'{name} matched in both directions through 120 further ticks, including PCM and frames')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, help='also test both save directions with this v2.1.0 EXE')
    options = parser.parse_args()
    check_image()
    check_rebuild()
    if options.baseline:
        cross_load(options.baseline.resolve())
