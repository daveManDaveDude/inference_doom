# SPDX-License-Identifier: GPL-2.0-or-later
"""Record format written by the native replay and streaming paths."""
fields = (
    'tic level skill x y feet angle hp armor keys weapon weapons bullets shells rockets '
    'kills items secrets total_k total_i total_s mode menu map shots damage bonus '
    'boss nextmap paused selected choice'
).split()
CAPTURE, LOG, SAMPLE = 0x80000000,0x40000000,0x20000000
