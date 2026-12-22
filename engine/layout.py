# SPDX-License-Identifier: GPL-2.0-or-later
"""Shared in-memory representation, all fields little-endian dwords."""
import math
from .bytes86 import *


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
SINE = blob(struct.pack('<10240f', *(math.sin(i*math.tau/8192) for i in range(10240))))
COSINE = SINE + 8192
pixels = var('pixels', W*H)
depth = var('depth', W*VIEW*4)
bgra = var('bgra', W*H*4)
buttons, pressed, turn, previous = (var(k) for k in 'buttons pressed turn previous'.split())
replay, quitgame, muted, music_off, mouse_on, fullscreen = (var() for _ in range(6))
fuzz_gun = var('fuzz_gun')
menu, cursor, selected, choice, paused = (var(k) for k in 'menu cursor selected choice paused'.split())

# Contiguous game state. Restarting a level restores it from its own IWAD data.
state_start = var('level')
level = state_start
skill, hp, armor, armorclass, weapons, weapon, backpack = (
    var(k) for k in 'skill hp armor armorclass weapons weapon backpack'.split())
ammo = var('ammo', 4*4)  # bullets, shells, rockets, cells
maximum = var('maximum', 4*4)
god = var('god')
inventory_size = int(god.p)+4-int(hp.p)
completed = var('completed')  # One bit per cleared level, carried between maps.
level_start = var('tic')
tic = level_start
px, py, angle, sector, eye, feet, vx, vy, vz, bob, cs, sn = (
    var(k) for k in 'x y angle sector eye feet vx vy vz bob cos sin'.split())
keys, kills, items, secrets, total_k, total_i, total_s, rng, hurt, bonus, suit, invisible, visor, reveal = (
    var(k) for k in 'keys kills items secrets monsters pickups hidden rng hurt bonus suit invisible visor reveal'.split())
firetime, flash, gunframe, flashframe, cooldown, shotcount, newweapon, gunoffset = (
    var(k) for k in 'firetime flash gunframe flashframe cooldown shots newweapon gunoffset'.split())
message, message_time, map_on, zoom, mode, waittime, nextmap, boss, face_time, noise, frozen = (
    var(k) for k in 'message message_time map zoom mode waittime nextmap boss face_time noise frozen'.split())
# mode 0 in play, 1 stats, 2 finale text, 3 destination map, 4 credits
intertime = var('intertime')
turnheld = var('turnheld')
line_end, sec_end, thing_end, bsp, special_list, boss_actions = (
    var(k) for k in 'line_end sec_end thing_end bsp special_list boss_actions'.split())
spawn_points, duration_field = var('spawn_points'), var('duration_field')

MAXLINES, MAXSECS, MAXTHINGS = 1400, 256, 768
sides = var('sides', MAXLINES*2*Side.size)
lines = var('lines', MAXLINES*L.size)
sectors = var('sectors', MAXSECS*S.size)
things = var('things', MAXTHINGS*T.size)
end_state = things.p + MAXTHINGS*T.size
level_size = end_state-level_start.p
state_size = end_state-state_start.p
save_slot = var('save_slot', state_size)
saved = var('saved')


def camera():
    mov(a, angle); band(a, 8191); mov(angle, a)
    mov(c, at(COSINE, a)); mov(cs, c)
    mov(c, at(SINE, a)); mov(sn, c)


def notify(text, duration=88):
    mov(message, string(text.upper()) if isinstance(text, str) else text)
    mov(message_time, duration)


def sound(addr):
    if addr:
        push(a); mov(a, addr); call('sound'); pop(a)


def one_of(reg, values, target):
    for v in values:
        cmp(reg, v); j('e', target)


def countdown(field):
    skip = unique()
    cmp(field, 0); j('le', skip); dec(field); mark(skip)
