// SPDX-License-Identifier: GPL-2.0-or-later
// In-memory resources to replace disk discovery, PWAD merging and WAD caching.
#include <stdarg.h>
#include "doomdef.h"
#include "w_wad.h"
#include "z_zone.h"
#include "m_misc.h"
#include "platform.h"
#include "indexes.h"

typedef struct { u32 offset, size; char name[8]; } Record;
const u8 *resource;
#ifdef PREPARED
void init_resources(void) {}
void *W_CacheLumpNum(int i,int tag)
{
    return (void*)(resource+((const u32*)resource)[i]);
}
int W_LumpLength(int i)
{
    const u32 *p=(const u32*)resource+i;
    return p[1]-p[0];
}
#else
static const Record *directory;
static lumpinfo_t headers[LUMP_COUNT], *slots[LUMP_COUNT];
lumpinfo_t **lumpinfo=slots;
unsigned int numlumps=LUMP_COUNT;
void init_resources(void)
{
    directory=(const Record*)resource;
    for (int i=0;i<LUMP_COUNT;i++) {
        slots[i]=&headers[i];
        memcpy(headers[i].name,directory[i].name,8);
    }
}

static char upper(char c) { return (unsigned)(c-'a')<26 ? c-32 : c; }
int compare_name(const char *a,const char *b,int n)
{
    for (int i=0;i<n;i++) {
        int d=upper(a[i])-upper(b[i]);
        if (d || !a[i]) return d;
    }
    return 0;
}
unsigned W_LumpNameHash(const char *s)
{
    unsigned h=0;
    for (int i=0; i<8 && s[i]; i++) h=h*33+upper(s[i]);
    return h;
}
int W_CheckNumForName(const char *s)
{
    for (int i=LUMP_COUNT-1;i>=0;i--)
        if(!compare_name(directory[i].name,s,8)) return i;
    return -1;
}
int W_GetNumForName(const char *s)
{
    int i=W_CheckNumForName(s);
    if(i<0) fatal_line(__LINE__);
    return i;
}
void *W_CacheLumpNum(int i,int tag)
{
    if ((unsigned)i>=LUMP_COUNT) fatal_line(__LINE__);
    return (void*)(resource+directory[i].offset);
}
void *W_CacheLumpName(const char *name,int tag) { return W_CacheLumpNum(W_GetNumForName(name),tag); }
int W_LumpLength(int i) { return (int)directory[i].size; }
#endif
void W_ReadLump(int i,void *to) { memcpy(to,W_CacheLumpNum(i,0),W_LumpLength(i)); }

void *Z_Malloc(int n,int tag,void *user)
{
    void *p=zone_alloc(n,tag==PU_LEVEL||tag==PU_LEVSPEC);
    if (user) *(void **)user=p;
    return p;
}
void Z_Free(void *p) { if(p) zone_free(p); }
boolean I_GetMemoryValue(unsigned off,void *p,int n) { memset(p,0,n); return true; }
boolean M_StringCopy(char *d,const char *s,size_t n)
{
    size_t i=0;
    if (!n) return false;
    while(i+1<n && s[i]) {d[i]=s[i];i++;}
    d[i]=0;
    return true;
}
// The status bar uses only fixed resource names with one-digit placeholders.
void E1_Name(char *dest, size_t n, const char *fmt, ...)
{
    va_list ap;
    va_start(ap,fmt);
    while(*fmt && n>1) {
        int c=*fmt++;
        if(c=='%') {fmt++;c=va_arg(ap,int)+'0';}
        *dest++=c;
        n--;
    }
    *dest=0;
    va_end(ap);
}
