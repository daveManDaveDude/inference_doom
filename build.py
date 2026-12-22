# SPDX-License-Identifier: GPL-2.0-or-later
"""Produce the one playable PE directly, using only Python's standard library."""
import hashlib
import json
from engine import (actors, assets, audio, automap, bytes86, combat, game, hud, maps,
                    move, player, replay, resources, save, specials, sprites, trace, windows, world)


def build():
    data = assets.Assets()
    maps.pack(data)
    for part in (world,sprites,specials,player,combat,actors,game,hud,audio):
        part.emit(data)
    for part in (trace,move,automap,windows,replay,save):
        part.emit()
    output = assets.ROOT / 'build'
    output.mkdir(exist_ok=True)
    exe = output / 'DOOM.exe'
    binary = bytes86.executable(resources.icons(data))
    exe.write_bytes(binary)
    offsets = {name:n for name,n in bytes86.labels.items() if '.' not in name}
    symbols = {
        'sha256': hashlib.sha256(binary).hexdigest(),
        'file_bytes': len(binary),
        'image_base': hex(bytes86.BASE),
        'entry_rva': hex(bytes86.TEXT - bytes86.BASE + offsets['entry']),
        'instruction_bytes': len(bytes86.code),
        'code_sha256': hashlib.sha256(bytes86.code).hexdigest(),
        'functions': {name:hex(bytes86.TEXT+n) for name,n in offsets.items()},
        'file_offsets': {name:hex(bytes86.HEADER_BYTES+n) for name,n in offsets.items()},
        'variables': {name:hex(v) for name,v in bytes86.variables.items()},
        'imports': [f'{dll}.{func}' for dll,func in bytes86.imports],
    }
    (output/'DOOM.map.json').write_text(json.dumps(symbols,indent=2)+'\n')
    print(f'{exe}  {len(binary):,} bytes ({len(bytes86.code):,} bytes of x86)')


if __name__ == '__main__':
    try:
        build()
    except assets.WadError as error:
        raise SystemExit(str(error)) from None
