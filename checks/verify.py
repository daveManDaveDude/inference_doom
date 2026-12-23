# SPDX-License-Identifier: GPL-2.0-or-later
"""Run the platform's native executable against the Windows reference hashes."""
import argparse
import hashlib
from itertools import groupby
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from time import perf_counter

from . import compat
from .image import require
from .protocol import fields as FIELDS
from .play import (BUILD, EXE, STATE, CAPTURE, LOG, SAMPLE, W, H, BACK, FORWARD,
                   RIGHT, LEFT, STRAFE_L, STRAFE_R, ENTER, ESC, SAVE, LOAD, PAUSE, MAPKEY, FIRE, RUN,
                   RESTART, MUTE, ARSENAL, W1, W2, W3, W4, W5, NIGHTMARE, MONSTER,
                   RESPAWN, hold, play, route,
                   save_frame)

if sys.platform == 'darwin':
    from .mac import check_image
else:
    from .image import check_image


# SHA-256 of all state records, all mixed PCM blocks and all BGRA frames,
# respectively, measured by playing each input recording through v1.0.0.
REFERENCE = {
    'e1m1': (
        '9dbce90955488bad07c817c399169ec60e0d3f9c288c1929baed9e660bab7ed8',
        'c4e0758d53b394d0e568cf17fcea9ca8c273a7154ce958018f257b2d14b23e7e',
        '4495db1e5c10e3891d628f27e1b8ffadae3559041597a37686018872813188f5',
    ),
    'episode': (
        '900258c5753907b4534a51cf230142adbf7e92b5c753ff7d53d1a98378677539',
        'dcb0469ef47cd642ea2afe8f63b38d062674d6c623d177585515e9f0d3c61afd',
        '63ef96ba546002dad8dd5ad24992d61c5a241ac2ed536f5bcf0acbdbc904926b',
    ),
    'secret': (
        'eb9db3e46bffe41efceecf5dff2d10c022e88003e7bad978ed19598da1fc49da',
        'cd732ec83ab55ddb04fcdc09a0c7fd53ea47d19bfba138f200674f08ce7b3f65',
        'b4144d762498d98b12641ab8e1da29306d3a61e9434ef04d7cfdb599dc80505c',
    ),
}


def picture(state, name):
    require(len(set(state.frame[:W*145*4])) > 12, f'Blank {name}')
    dest = BUILD if name in ('hangar','barons') else BUILD/'screens'
    dest.mkdir(exist_ok=True)
    save_frame(state.frame,dest/(name+'.png'),3 if name == 'hangar' else 2,aspect=True)


def mark(commands, index, flags):
    mask, turn = commands[index]
    commands[index] = mask | flags, turn


# Episode recording index, right edge and expected digits. The 41 x 12 crops
# cover both ways a leading zero can appear, without storing any WAD artwork.
CLOCKS = {
    3058: (144, '1:02', '13305462262b773ee5d8ebdad196619b72d095ad175685d454d6d8cd3d4ce862'),
    5710: (304, '2:00', '532ddc72d121d3790bade62fb0c9dca8e2b2a95db05377f79cd78572c568defc'),
}


def campaign(name, levels, skill, captures):
    commands = route(name)
    for i in captures:
        mark(commands, i, CAPTURE)
    if name == 'episode':
        for i in CLOCKS:
            mark(commands, i, CAPTURE)
    states = play([(mask | SAMPLE, turn) for mask, turn in commands], levels[0], skill)
    records, pcm = hashlib.sha256(), hashlib.sha256()
    for s in states:
        records.update(STATE.pack(*(getattr(s, key) for key in FIELDS)))
        pcm.update(s.samples)
        del s.samples
    require(records.hexdigest() == REFERENCE[name][0], f'{name} state differs from v1.0.0')
    require(pcm.hexdigest() == REFERENCE[name][1], f'{name} audio differs from v1.0.0')
    for i, image in captures.items():
        picture(states[i], image)
    require(all(s.hp > 0 and s.skill == skill and s.menu == 0 for s in states),
            f'{name} died, changed skill or opened the menu')
    chunks = [(lvl, list(seq)) for lvl, seq in groupby(states, key=lambda s: s.level)]
    require([lvl for lvl, _ in chunks] == levels, f'{name} took a wrong exit')
    for (level, seq), (target, nxt) in zip(chunks, chunks[1:]):
        modes = [mode for mode, _ in groupby(seq, key=lambda s: s.mode)]
        require(modes == [0, 1, 3] and seq[-1].nextmap == target,
                f'E1M{level} did not pass through both intermission screens')
        for field in ['hp','armor','weapon','weapons','bullets','shells','rockets']:
            require(getattr(seq[-1],field) == getattr(nxt[0],field),
                    f'E1M{target} lost {field}')
        require(nxt[0].keys == 0 and nxt[0].tic == 0, 'Level state not reset')
    if name == 'episode':
        for i,(right,expected,digest) in CLOCKS.items():
            s = states[i]
            crop = b''.join(s.frame[4*(y*W+right-41):4*(y*W+right)] for y in range(145,157))
            require(s.mode == 1 and hashlib.sha256(crop).hexdigest() == digest,
                    f'E1M{s.level} results clock should show {expected}')
        print('Results clocks matched elapsed time 1:02 and par time 2:00')
        require(states[-1].mode == 2 and states[-1].hp <= 10, 'Missing finale')
        require([v for v, _ in groupby(chunks[-1][1],key=lambda s: s.boss)] == [2,1,0],
                'Both Barons must die')
        ending = play(route(name) + hold(50) + hold(1,ENTER|CAPTURE) +
                      hold(1) + hold(1,ENTER|CAPTURE) + hold(1) + hold(1,ENTER), 1, skill)
        require(ending[-3].mode == 4 and ending[-1].level == 1 and ending[-1].mode == 0,
                'Finale did not lead through credits to Hangar')
        picture(ending[-5], 'story')
    elif name == 'e1m1':
        require(states[-1].hp == 37 and states[-1].bullets == 1 and
                states[-1].shells == 4 and chunks[0][1][-1].kills == 4,
                'Hangar combat results changed')
    print(f'{name}: {len(states):,} tics, maps {levels}, '
          f'{sum(seq[-1].kills for _,seq in chunks)} kills, '
          f'{states[-1].hp} HP at end, no cheats or deaths', flush=True)
    return states


def save_check(episode):
    # Save inside Central Processing with inventory carried in from E1M5.
    i = next(i for i,s in enumerate(episode) if s.level == 6 and s.keys == 7) + 36
    commands = route('episode')
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        path = Path(tmp)
        seq = play(commands[:i]+hold(1,SAVE)+hold(8,FORWARD)+hold(1,LOAD),1,0,directory=path)
        require(vars(seq[-1]) == vars(episode[i-1]), 'In-process quickload differed')
        file = path/'inference-doom.sav'
        require(file.is_file() and not file.with_suffix('.sav.tmp').exists(), 'Save not committed')
        seq = play(hold(1,LOAD)+commands[i:i+120],9,4,directory=path)
        require([vars(s) for s in seq] == [vars(s) for s in episode[i-1:i+120]],
                'New-process quickload diverged')
        file.write_bytes(file.read_bytes()[:64])
        seq = play(hold(1,LOAD)+hold(1),4,1,directory=path)
        require(seq[-1].level == 4 and seq[-1].tic == 1, 'Bad save changed the game')
    print('Quickload matched in memory and in a fresh process, including 120 subsequent tics')


def controls_check():
    seq = play(hold(10,FORWARD)+hold(1,PAUSE)+hold(35,FORWARD)+hold(1,PAUSE)+
               hold(1,MAPKEY|CAPTURE)+hold(1,ESC|CAPTURE)+hold(5,FORWARD))
    require(seq[9].x == seq[45].x and seq[9].y == seq[45].y and seq[45].paused,
            'Pause did not freeze movement')
    require(seq[47].map and seq[48].menu and seq[-1].tic == seq[47].tic,
            'Map or menu did not work')
    seq = play([(ESC|CAPTURE,0)] + [(key,0) for key in
                (0,FORWARD,0,FORWARD,0,ENTER|CAPTURE,0,ESC,0,ESC)])
    require([seq[i].menu for i in (0,6,8,10)] == [1,2,1,0], 'Controls page')
    picture(seq[0],'menu')
    picture(seq[6],'controls')
    seq = play(hold(6,LEFT)+hold(1)+hold(6,RIGHT|RUN))
    require((seq[4].angle,seq[5].angle,seq[-1].angle) == (2248,2328,1968),
            'Keyboard turn acceleration')
    choices = [ESC,BACK,RIGHT,BACK,LEFT,LEFT,FORWARD,ENTER]
    seq = play([(v,0) for key in choices for v in [0,key]])
    require((seq[-1].level,seq[-1].skill,seq[-1].menu) == (2,0,0), 'Menu selection')
    seq = play(hold(1,FORWARD|RUN)+hold(10)+hold(1,RESTART))
    require(seq[-1].tic == 0 and seq[-1].y == -3616, 'Restart')
    for key, delta in [(STRAFE_L,-0.75), (STRAFE_R,0.75), (STRAFE_L|RUN,-1.25), (STRAFE_R|RUN,1.25)]:
        s = play(hold(1,key))[0]
        require((s.x, s.y) == (1056+delta, -3616), f'Strafe direction or speed for {key:#x}')
    counts = []
    for skill in [0,1,2,4,NIGHTMARE]:
        s = play(hold(1,CAPTURE), 1, skill)[0]
        require(s.hp == 100 and s.bullets == 50 and s.weapon == 2, 'Fresh inventory')
        counts.append(s.total_k)
    require(counts[0] == counts[1] < counts[2] < counts[3] == counts[4], 'Monster filtering')
    sound = play(hold(10,FIRE|SAMPLE))
    quiet = play(hold(1,MUTE)+hold(10,FIRE|SAMPLE))
    require(any(any(s.samples) for s in sound) and all(not any(s.samples) for s in quiet[1:]),
            'PCM output / mute')
    require(sound[-1].bullets == 49, 'Gun did not fire')
    print('Pause, automap, skill selection, restart, firing, PCM and mute passed')


def weapons_check():
    # Separate from the three cheat-free playthroughs. Use the in-game arsenal
    # cheat to exercise even the weapons the recorded player never selects.
    for slot, weapon in [(W1,6),(W1,1),(W2,2),(W3,3),(W4,4),(W5,5)]:
        commands = hold(1,ARSENAL) + hold(1,slot) + hold(26)
        if weapon == 1:
            commands += hold(1,W1) + hold(26)
        seq = play(commands + hold(1,FIRE) + hold(9) + hold(1,CAPTURE))
        state = seq[-1]
        require(state.weapon == weapon and any(s.shots for s in seq[-11:]),
                f'Weapon {weapon} did not fire')
        if weapon in (2,3,4,5):
            expected = {2:(199,50,50),3:(200,49,50),4:(199,50,50),5:(200,50,49)}
            require((state.bullets,state.shells,state.rockets) == expected[weapon], 'Ammo')
    print('Separate arsenal check exercised all six weapons')


def nightmare_check():
    # Play the same opening twice. Only one player steps away from the
    # shotgunner's original spawn point before the first successful RNG roll.
    base = route('respawn')
    for move in (0,FORWARD):
        q = base+hold(12,move)+hold(332)
        data = bytearray(struct.pack('<4sII',b'IDMO',1,NIGHTMARE))
        for i,(buttons,turn) in enumerate(q):
            flags = LOG|SAMPLE if i >= len(q)-2 else 0
            data.extend(struct.pack('<Ii',buttons|flags,turn))
        proc = subprocess.run([EXE,'-stream'],input=data,capture_output=True,timeout=10,check=True)
        pos = 0
        for tick in (863,864):
            state = dict(zip(FIELDS,STATE.unpack_from(proc.stdout,pos)))
            require(state['tic'] == tick and state['kills'] == 2 and state['shells'] == 6,
                    'Nightmare opening or double ammunition changed')
            pos += STATE.size
            ns,nt = struct.unpack_from('<II',proc.stdout,pos+24)
            pos += 32+ns*16
            x,y,_,hp,flags,kind = struct.unpack_from('<3f3i',proc.stdout,pos+79*24)
            pos += nt*24
            require(kind == 9 and (x,y) == (240,-3376), 'Shotgunner moved')
            if tick == 864 and move:
                require(flags & MONSTER and hp == 30, 'Missing Nightmare respawn')
            else:
                require(flags & RESPAWN and hp <= 0, 'Premature or blocked respawn')
    print('Nightmare respawn waited for a clear spawn point')


def stream_check():
    header = struct.pack('<4sII',b'IDMO',1,2)
    packet = struct.pack('<Ii',FORWARD|LOG,0)
    cases = [(header+packet,0), (header+packet[:5],2), (b'bad',2),
             (struct.pack('<4sII',b'IDMO',10,2),2), (struct.pack('<4sII',b'IDMO',1,3),2)]
    for data,expected in cases:
        proc = subprocess.run([EXE,'-stream'],input=data,capture_output=True,timeout=10)
        require(proc.returncode == expected, 'Unexpected status on pipe close')
        if expected == 0:
            require(STATE.unpack(proc.stdout)[0] == 1, 'Missing state at pipe EOF')


def window_check():
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        subprocess.run([EXE,'-windowtest'], cwd=tmp, timeout=20, check=True)
        metrics = struct.unpack('<11If2I',(Path(tmp)/'window.bin').read_bytes())
    commands = hold(70,FORWARD)
    commands[12] = (FORWARD|FIRE,0)
    if sys.platform == 'darwin':
        # The private AppKit drag moves 32 points to the right.
        commands[13] = (FORWARD|FIRE,-96)
    s = play(commands)[-1]
    require(metrics[10:] == (s.tic,s.y,s.bullets,s.angle), 'Window input differed from replay')
    if sys.platform == 'darwin':
        elapsed = (metrics[4] - metrics[3]) & 0xffffffff
        require(metrics[9] == H, 'Core Graphics image had the wrong height')
        require(1900 <= elapsed < 5000, f'Unexpected 70-tic duration of {elapsed} ms')
        if metrics[6] == 0:
            require(metrics[8] == 0 and metrics[0] > 2 and 0 < metrics[1] <= 70,
                    'Audio Queue opened but did not deliver PCM')
        # Hangar's first two seconds have 51 messages plus 16 channel
        # volume settings and 32 all-notes-off / all-sound-off messages.
        if metrics[7] == 0 or metrics[2]:
            require(metrics[7] == 0 and metrics[2] == 99, 'Music playback differed')
        print(f'AppKit input and presentation matched, 70 ticks in {elapsed} ms. '
              f'Audio Queue, DLS and enqueue results {metrics[6:9]}, '
              f'{metrics[1]} PCM blocks consumed, {metrics[2]} MIDI messages')
        return
    require(metrics[9] == H, 'GDI did not present 200 scanlines')
    print(f'Window input and presentation matched, 70 ticks in {metrics[4]-metrics[3]} ms. '
          f'waveOutOpen, midiOutOpen and waveOutWrite results {metrics[6:9]}')


def render_all(name, level, skill, expected):
    """Render each tic in the actual engine and stream frames without storing gigabytes."""
    start = perf_counter()
    digest = hashlib.sha256()
    with subprocess.Popen([EXE,'-stream'], stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          cwd=BUILD) as p:
        try:
            p.stdin.write(struct.pack('<4sII',b'IDMO',level,skill))
            for i,(buttons,turn) in enumerate(route(name)):
                p.stdin.write(struct.pack('<Ii',buttons|LOG|CAPTURE,turn))
                p.stdin.flush()
                packet = p.stdout.read(STATE.size)
                require(STATE.unpack(packet) == tuple(vars(expected[i])[k] for k in FIELDS),
                        f'Rendering altered gameplay at {name} tic {i}')
                frame = p.stdout.read(W*H*4)
                require(len(frame) == W*H*4, f'Short frame at {name} tic {i}')
                digest.update(frame)
                if i and i % 4000 == 0:
                    print(f'  {name} rendered {i:,} tics', flush=True)
            p.stdin.write(struct.pack('<II',0xffffffff,0))
            p.stdin.flush()
            require(p.wait(timeout=10) == 0, 'Renderer exited abnormally')
        finally:
            if p.poll() is None:
                p.kill()
    require(digest.hexdigest() == REFERENCE[name][2], f'{name} picture differs from v1.0.0')
    print(f'{name} rendered {len(expected):,} frames in {perf_counter()-start:.1f}s, '
          f'SHA256 {digest.hexdigest()}', flush=True)


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--render-all',action='store_true',
                      help='also render, stream and hash all 32,014 frames')
    args.add_argument('--window',action='store_true',help='exercise a hidden, muted game window')
    opts = args.parse_args()
    check_image()
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        subprocess.run([EXE, '-selftest'], cwd=tmp, timeout=10, check=True)
        require(not list(Path(tmp).iterdir()), 'The self-test created unexpected files')
    print('Standalone self-test passed')
    stream_check()
    checks = [
        ('e1m1',[1,2],2,{0:'hangar',415:'shoot',1559:'exit',1590:'destination',1603:'next'}),
        ('episode',list(range(1,9)),0,{20826:'barons',20900:'fireball'}),
        ('secret',[3,9,4],0,{2141:'military-base'}),
    ]
    for name, levels, skill, captures in checks:
        states = campaign(name, levels, skill, captures)
        if name == 'episode':
            save_check(states)
        if opts.render_all:
            render_all(name,levels[0],skill,states)
    print('Every recorded state and PCM block matched v1.0.0')
    controls_check()
    weapons_check()
    nightmare_check()
    compat.pictures()
    compat.saves()
    if opts.window:
        window_check()


if __name__ == '__main__':
    main()
