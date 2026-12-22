# SPDX-License-Identifier: GPL-2.0-or-later
"""Hand-authored x86 emitters for the game and its Windows host.

The byte writer has one address space per build. Importing the shared layout
reserves its variables first, then each subsystem adds code and tables. Plain
integers are constants. VA marks pointers which need a PE base relocation.

Inside emitted routines a, c, d, b, sp, bp, si, di denote EAX through EDI in
encoding order. Scalar floating-point helpers refer to XMM0..7 by number.
Internal calls have explicit register conventions at the call sites. The
Win32 API boundary uses stdcall. The game runs on one thread.
"""
