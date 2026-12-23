// SPDX-License-Identifier: GPL-2.0-or-later
// Small ISO C primitives used by the freestanding MinGW build.
#include <stddef.h>
void *memcpy(void *d,const void *s,size_t n)
{
    unsigned char *p=d;
    const unsigned char *q=s;
    while (n--) *p++=*q++;
    return d;
}
void *memset(void *d,int v,size_t n)
{
    unsigned char *p=d;
    while(n--) *p++=(unsigned char)v;
    return d;
}
void *memmove(void *d,const void *s,size_t n)
{
    if ((const unsigned char*)d<=(const unsigned char*)s) return memcpy(d,s,n);
    while(n) {--n; ((unsigned char *)d)[n]=((const unsigned char*)s)[n];}
    return d;
}
int memcmp(const void *a,const void *b,size_t n)
{
    const unsigned char *p=a,*q=b;
    while(n--) {int d=*p++-*q++; if(d) return d;}
    return 0;
}
size_t strlen(const char *s)
{
    const char *p=s;
    while(*p) p++;
    return p-s;
}
