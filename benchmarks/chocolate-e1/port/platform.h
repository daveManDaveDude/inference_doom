// SPDX-License-Identifier: GPL-2.0-or-later
#ifndef E1_PLATFORM
#define E1_PLATFORM
#include <stdint.h>
typedef unsigned char u8;
typedef unsigned int u32;
typedef signed short s16;
typedef struct { int8_t forward, side; int16_t turn; u32 buttons; } Input;
enum {
    UP=1, DOWN=2, LEFT=4, RIGHT=8, STRAFE_L=16, STRAFE_R=32, RUN=64, FIRE=128,
    USE=256, MAP=512, ESC=1024, ENTER=2048, ONE=4096, TWO=8192, THREE=16384,
    FOUR=32768, FIVE=65536, SAVE=1<<17, LOAD=1<<18, MUTE=1<<19,
    MOUSE=1<<20, RESTART=1<<21, FULL=1<<22, MUSIC=1<<23, PLUS=1<<24,
    MINUS=1<<25, PAUSE=1<<26, GOD=1<<27, ARSENAL=1<<28,
    CAP_VIEW=1u<<29, CAP_PCM=1u<<30, CAP_RGB=1u<<31
};
enum { WIDTH=320, HEIGHT=200, AREA=WIDTH*HEIGHT, SAMPLES=315 };
enum { LEVEL, RESULTS, STORY, DEST, CREDITS };
extern const u8 *resource;
extern u8 pixels[AREA];
extern u32 colors[256];
extern s16 pcm[SAMPLES];
extern int mouse_on, silent, no_music, menuactive, paused, quit_now, scene;
extern int selected, map_choice, skill_choice, stage_tics, destination, visited;
extern int sound_count, midi_count, track, alert;
extern const char *message;
extern u32 pressed;
void fatal_line(int line) __attribute__((noreturn));
void reset_zone(void);
void *zone_alloc(int n,int level);
void zone_free(void *address);
void toggle_fullscreen(void);
void midi_out(u32 msg);
int save_data(void *data,int len,int saving);
int compare_name(const char *a,const char *b,int n);
void init_game(int level,int skill);
void tick(Input in);
void draw(void);
void overlays(void);
void get_status(int *values);
int diagnostic_state(int *dest);
void rgb_frame(u32 *dest);
void mix(void);
void change_song(int which);
void music_step(void);
void notice(const char *);
void init_resources(void);
void cancel_sounds(void);
enum { NFIELDS=48 };
#endif
