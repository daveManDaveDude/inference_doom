# SPDX-License-Identifier: GPL-2.0-or-later
"""Additional Windows v2 reference values for screens and portable quicksaves."""
from hashlib import sha256
from pathlib import Path
import struct
import sys
import tempfile

from engine.layout import (ARSENAL, BACK, ENTER, ESC, FIRE, FORWARD, FULL, GOD, LEFT,
                           LOAD, MAPKEY, MINUS, MOUSE, MUSIC, MUTE, PAUSE, PLUS, RESTART,
                           RIGHT, SAVE, USEKEY, W1, W2, W3, W4, W5)
from .image import require
from .play import BUILD, CAPTURE, hold, play, route


def taps(*keys):
    return [(mask, 0) for key in keys for mask in (key, 0)]


def pictures():
    # Each digest covers every requested BGRA picture in input order. These
    # isolated control tests can use cheats. The three campaigns still cannot.
    menus = taps(ESC, FORWARD, FORWARD, ENTER, ESC, BACK, BACK, BACK, LEFT, RIGHT,
                 BACK, LEFT, LEFT, ENTER, RIGHT, RIGHT, BACK, ENTER, BACK, ENTER, ESC)
    settings = [(FORWARD, 0), (MAPKEY, 0)] + taps(
        PLUS, PLUS, PLUS, MINUS, MINUS, MINUS, MINUS, MINUS, MINUS, MAPKEY,
        MUTE, MUSIC, MOUSE, PAUSE, PAUSE, GOD, ARSENAL, RESTART, FULL)
    weapons = hold(1, ARSENAL)
    for key in (W3, W4, W5, W1, W1, W2):
        weapons += hold(1, key) + hold(31) + hold(19, FIRE) + hold(9)
    death = hold(175, FORWARD | FIRE) + hold(35) + hold(1, USEKEY)
    cases = [
        ('menu', menus, 1, 2, 1, '86109653bb9594f4a1245960a19329e744e955c454fe485e5e98979fe9e9e1bf'),
        ('settings', settings, 1, 2, 1, '0588aff7b9831b99ff36ea862b002ac114f17e4f01d27951e2d8a0f7164552f1'),
        ('weapons', weapons, 1, 2, 6, '2a51083a02a7c27f0ddc3dca6d039cd35fc490f1ca02f98fbab1d2d857192978'),
        ('death', death, 5, 8, 5, 'db8046643a484596af07e49ba55ec21161242a617ba462146d1ad95d526685bc'),
    ]
    for name, inputs, level, skill, stride, expected in cases:
        commands = [(mask | CAPTURE if i % stride == 0 or i == len(inputs)-1 else mask, turn)
                    for i, (mask, turn) in enumerate(inputs)]
        states = play(commands, level, skill)
        digest = sha256()
        for state in states:
            if hasattr(state, 'frame'):
                digest.update(state.frame)
        require(digest.hexdigest() == expected, f'{name} pictures differ from Windows v2')
        if name == 'death':
            require((states[-2].hp, states[-2].tic, states[-1].hp, states[-1].tic) == (0,128,100,0),
                    'Death or restart timing changed')
    print('Menu, automap zoom, weapon changes and death pictures matched Windows v2')


def saves():
    # Drawing updates the explored-line flags. Draw the same tics each time
    # before comparing the complete IDS1 file with the Windows engine's bytes.
    cases = [
        ('e1m1', 1, 2, 550, 'b09cdc59b2e3c545b5698080633f4e11e9203cebb75f5df775a3302629366901'),
        ('secret', 3, 0, 3400, '34f7224cc3523dd3fed69ec8b6b158daaad2281fd28cb7ae21525fd84986ba4f'),
        ('episode', 1, 0, 17000, '8114275773b4a604c758b4637624a4b8c8b7daa02601fcce19c9ddd8e26c6464'),
    ]
    for name, level, skill, n, expected in cases:
        commands = [(mask | CAPTURE if i % 100 == 0 else mask, turn)
                    for i, (mask, turn) in enumerate(route(name)[:n])]
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            play(commands+hold(1, SAVE), level, skill, directory=Path(tmp))
            data = (Path(tmp)/'inference-doom.sav').read_bytes()
            require(sha256(data).hexdigest() == expected, f'{name} save differs from Windows v2')
    print('Quicksave bytes matched Windows v2 in E1M1, E1M9 and E1M7')
    if sys.platform == 'darwin':
        mac_save_errors()


def mac_save_errors():
    """A failed load must leave the current game playable, and a failed write must keep the RAM slot."""
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        path = Path(tmp)
        save = path/'inference-doom.sav'
        play(hold(16, FORWARD)+hold(1, SAVE), directory=path)
        original = save.read_bytes()

        def reject(data):
            save.write_bytes(data)
            a, b = play(hold(1, LOAD)+hold(1), 7, 2, directory=path)
            require((a.level, a.tic, b.tic) == (7, 0, 1), 'Invalid save changed the live game')

        # Magic, length, level, skill, health, armour class, weapons and ammo.
        for offset, value in [(0,0), (4,1480), (8,10), (12,3), (16,0), (16,201), (24,3),
                              (28,127), (32,0), (32,7), (36,2), (40,401), (44,101), (52,601), (72,2)]:
            bad = bytearray(original)
            struct.pack_into('<I', bad, offset, value)
            reject(bad)
        reject(original[:128])
        partial = bytearray(original + b'x')
        struct.pack_into('<I', partial, 4, len(partial))
        reject(partial)
        maximum = bytearray(original.ljust(0x1805c4, b'\0'))
        struct.pack_into('<I', maximum, 4, len(maximum))
        reject(maximum + b'x')

        save.write_bytes(original)
        other = path/'inference-doom.sav.tmp'
        other.write_bytes(b'existing')
        states = play(hold(4, LEFT)+hold(1, SAVE)+hold(12)+hold(1, LOAD), 4, 2, directory=path)
        require(states[-1].tic == 4 and states[-1].level == 4 and save.read_bytes() == original
                and other.read_bytes() == b'existing', 'Save collision lost data or RAM slot')
    print('Rejected 18 bad saves and preserved the RAM slot on a write conflict')


if __name__ == '__main__':
    pictures()
    saves()
