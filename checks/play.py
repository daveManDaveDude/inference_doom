# SPDX-License-Identifier: GPL-2.0-or-later
"""Drive the actual executable with tic commands, collect its output and save frames."""
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib
from types import SimpleNamespace

from .protocol import fields, CAPTURE, LOG, SAMPLE
from engine.layout import *

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build'
EXE = BUILD / ('DOOM' if sys.platform == 'darwin' else 'DOOM.exe')
STATE = struct.Struct('<3i3f' + 'i'*(len(fields)-6))


def save_frame(frame, path, scale=1, aspect=False):
    """Encode a native BGRA framebuffer as PNG using only the standard library."""
    def chunk(tag, data):
        return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))
    lines = []
    for y in range(H):
        row = frame[y*W*4:(y+1)*W*4]
        rgb = b''.join(row[x:x+3][::-1]*scale for x in range(0,len(row),4))
        lines.append(b'\0'+rgb)
    height = scale * (W*3//4 if aspect else H)
    rows = b''.join(lines[y*H//height] for y in range(height))
    path.write_bytes(b'\x89PNG\r\n\x1a\n' +
                     chunk(b'IHDR',struct.pack('>IIBBBBB',W*scale,height,8,2,0,0,0))+
                     chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b''))


def route(name):
    """Each row is a repeat count, a button mask in hex and a signed turn."""
    path = Path(__file__).with_name('routes') / (name+'.txt')
    commands = []
    for line in path.read_text().splitlines():
        count, mask, delta = line.split()
        buttons_, angle_ = int(mask,16), int(delta)
        # The fixtures may only use movement, attack, use, enter and weapons.
        allowed = (USEKEY*2-1) | ENTER | W1 | W2 | W3 | W4 | W5
        if buttons_ & ~allowed or not -4096 <= angle_ <= 4095 or int(count) < 1:
            raise ValueError(f'Disallowed command in {path.name}: {line}')
        commands.extend(hold(int(count),buttons_,angle_))
    return commands


def play(commands,level=1,skill=2,timeout=30,directory=None):
    if directory is None:
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            return play(commands,level,skill,timeout,Path(tmp))
    data = bytearray(struct.pack('<4sII',b'IDMO',level,skill))
    for buttons_,turn_ in commands:
        data.extend(struct.pack('<Ii',buttons_|LOG,turn_))
    (directory/'controls.bin').write_bytes(data)
    proc = subprocess.run([EXE,'-replay'],cwd=directory,timeout=timeout)
    capture = directory/'capture.bin'
    if proc.returncode:
        raise RuntimeError(f'{EXE.name} returned 0x{proc.returncode:08x} after '
                           f'{capture.stat().st_size if capture.exists() else 0} bytes')
    output = capture.read_bytes()
    states = []
    pos = 0
    for mask,_ in commands:
        s = SimpleNamespace(**dict(zip(fields,STATE.unpack_from(output,pos))))
        pos += STATE.size
        if mask&SAMPLE:
            s.samples = output[pos:pos+630]
            pos += 630
        if mask&CAPTURE:
            s.frame = output[pos:pos+W*H*4]
            pos += W*H*4
        states.append(s)
    if pos != len(output):
        raise ValueError(f'Capture length {len(output)} differs from expected {pos}')
    return states


def hold(n,keys_=0,turn_=0):
    return [(keys_,turn_)]*n
