// SPDX-License-Identifier: GPL-2.0-or-later
// Fixed build for the vetted E1 resource. No command line overrides or network state.
#ifndef E1_SCOPE
#define E1_SCOPE
#include <stdio.h>
#include <string.h>
#include "doomstat.h"
#include "i_system.h"
#include "m_argv.h"
#include "m_misc.h"
#include "deh_str.h"
#include "platform.h"
#ifdef PREPARED
#include "indexes.h"
#include "fast.h"
#endif
#define M_CheckParm(s) 0
#define M_CheckParmWithArgs(s,n) 0
#define printf(...) ((void)0)
#define fprintf(...) ((void)0)
#define I_ConsoleStdout() 0
#define I_Tactile(a,b,c) ((void)0)
#define I_Error(...) fatal_line(__LINE__)
#define strncasecmp(a,b,n) compare_name(a,b,n)
#define gamemode shareware
#define gamemission doom
#define gameversion exe_doom_1_9
#define gamevariant vanilla
#define gameepisode 1
#define modifiedgame 0
#define consoleplayer 0
#define displayplayer 0
#define netgame 0
#define deathmatch 0
#define demoplayback 0
#define demorecording 0
#define singledemo 0
#define devparm 0
#define nomonsters 0
#define fastparm 0
#define timelimit 0
#define precache 0
#define NetUpdate() ((void)0)
#define W_Reload() ((void)0)
#define HU_Start() ((void)0)
#define W_ReleaseLumpNum(x) ((void)0)
#define W_ReleaseLumpName(x) ((void)0)
#define Z_FreeTags(a,b) reset_zone()
#undef Z_ChangeTag
#define Z_ChangeTag(a,b) ((void)0)
#ifdef E1_TIGHT
// This episode never spawns floating actors, lost souls, or hanging monsters.
// tight.py verifies the actual flag sets against info.c.
#define MF_FLOAT 0
#define MF_INFLOAT 0
#define MF_SKULLFLY 0
#define MF_NOCLIP 0
#define MF_TELEPORT 0
#define MF_SPAWNCEILING 0
#define CF_NOCLIP 0
#define CF_NOMOMENTUM 0
#ifdef E1_RENDERER
#define scaledviewwidth 320
#define viewwidth 320
#define viewheight 168
#define viewwindowx 0
#define viewwindowy 0
#define centerx 160
#define centery 84
#define centerxfrac (160*FRACUNIT)
#define centeryfrac (84*FRACUNIT)
#define projection centerxfrac
#define detailshift 0
#define pspritescale FRACUNIT
#define pspriteiscale FRACUNIT
#endif
#endif
#endif
