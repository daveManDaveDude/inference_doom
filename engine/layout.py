# SPDX-License-Identifier: GPL-2.0-or-later
"""Fixed data formats shared between the WAD converter and the game."""
from .storage import Address


class L:
    # Endpoints, delta, length and reciprocal squared length are floats.
    x, y, x2, y2, dx, dy, length, inv, front, back, flags, special, tag, trigger, key, actions, seen, button, size = range(0, 76, 4)


class Side:
    sector, xoff, yoff, top, bottom, mid, switch, alt, size = range(0, 36, 4)


class S:
    floor, ceil, flat, roof, light, special, tag, original, dark, motion, target, speed, timer, home, phase, found, size = range(0, 68, 4)


class T:
    x, y, z, angle, sector, info, state, tics, hp, flags, kind, radius, mask, awake, reaction, move, dx, dy, dz, owner, ttl, size = range(0, 88, 4)


class Info:
    spawn, see, pain, melee, attack, death, gore, speed, chance, sight, hurt, die, size = range(0, 52, 4)


class Frame:
    pics, time, action, nxt, bright, fast_time, size = range(0, 28, 4)


class Pic:
    width, height, left, top, pixels = range(0, 20, 4)


class Node:
    x, y, dx, dy, right, left, size = range(0, 28, 4)


# Thing flags, trigger types and sector motions
SOLID, SHOOT, MONSTER, PICKUP, ITEM, SHADOW, MISSILE, DROP, AMBUSH, RESPAWN = (1 << i for i in range(10))
NIGHTMARE = 8
SKILLS = (0, 1, 2, 4, NIGHTMARE)
USE, CROSS, GUN = 1, 2, 3
OPEN, DOOR, CLOSE, LIFT, FLOOR, DARK, TELEPORT, STAIRS = range(1, 9)
ACTIONS = ['NULL', 'A_Look', 'A_Chase', 'A_FaceTarget', 'A_PosAttack', 'A_SPosAttack',
           'A_TroopAttack', 'A_SargAttack', 'A_BruisAttack', 'A_Explode', 'A_BossDeath',
           'A_Fall', 'A_Scream', 'A_Pain']

# Bit positions used by both the Windows input path and recording playback.
FORWARD, BACK, LEFT, RIGHT, STRAFE_L, STRAFE_R, RUN, FIRE, USEKEY, MAPKEY, ESC, ENTER, \
    W1, W2, W3, W4, W5, SAVE, LOAD, MUTE, MOUSE, RESTART, FULL, MUSIC, PLUS, MINUS, PAUSE = (
        1 << i for i in range(27))

GOD, ARSENAL = 1 << 27, 1 << 28
W, H, VIEW = 320, 200, 168

MAXLINES, MAXSECS, MAXTHINGS = 1400, 256, 768
ammo = Address(0x500120)
px = Address(0x50014c)
total_s = Address(0x500194)
message = Address(0x5001d4)
line_end = Address(0x500208)
sides = Address(0x510000)
lines = Address(0x530000)
sectors = Address(0x550000)
things = Address(0x560000)
