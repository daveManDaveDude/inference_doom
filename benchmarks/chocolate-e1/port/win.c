// SPDX-License-Identifier: GPL-2.0-or-later
// Single-file Win32 platform for the E1 experiment, 23 Dec 2026.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <mmsystem.h>
#include "platform.h"

static HANDLE zone;
static HWND window;
static HINSTANCE instance;
static HWAVEOUT wave;
static HMIDIOUT midi;
static u32 rgb[AREA];
static BITMAPINFO bitmap={{sizeof(BITMAPINFOHEADER),WIDTH,-HEIGHT,1,32,BI_RGB}};
static int testing,shown,fullscreen;
static RECT normal;
static DWORD win_style=WS_OVERLAPPEDWINDOW;
static int write_all(HANDLE f,const void *buf,DWORD n)
{
    DWORD k;
    return WriteFile(f,buf,n,&k,NULL)&&k==n;
}
static int read_all(HANDLE f,void *buf,DWORD n)
{
    DWORD k;
    for(DWORD done=0;done<n;done+=k) {
        if(!ReadFile(f,(u8*)buf+done,n-done,&k,NULL)||!k)return done?-1:0;
    }
    return 1;
}
void fatal_line(int n) { ExitProcess(1000+n); }
void reset_zone(void)
{
    if(zone)HeapDestroy(zone);
    zone=HeapCreate(0,0,0);
    if(!zone)fatal_line(__LINE__);
}
void *zone_alloc(int bytes,int level)
{
    HANDLE h=level?zone:GetProcessHeap();
    HANDLE *p=HeapAlloc(h,HEAP_ZERO_MEMORY,sizeof(HANDLE)+bytes);
    if(!p)fatal_line(__LINE__);
    *p=h;
    return p+1;
}
void zone_free(void *p)
{
    HANDLE *base=(HANDLE*)p-1;
    HeapFree(*base,0,base);
}
int save_data(void *data,int len,int saving)
{
    static WCHAR name[MAX_PATH+24],temp[MAX_PATH+24];
    DWORD n=GetModuleFileNameW(NULL,name,MAX_PATH);
    if(!n||n>=MAX_PATH)return 0;
    while(n && name[n-1]!=L'\\')n--;
    lstrcpyW(name+n,L"chocolate-e1.sav");
    lstrcpyW(temp,name);
    lstrcatW(temp,L".tmp");
    HANDLE f=CreateFileW(saving?temp:name,saving?GENERIC_WRITE:GENERIC_READ,0,NULL,
                         saving?CREATE_ALWAYS:OPEN_EXISTING,0,NULL);
    if(f==INVALID_HANDLE_VALUE)return 0;
    int ok;
    if(saving) ok=write_all(f,data,len);
    else {
        DWORD size=GetFileSize(f,NULL);
        ok=size<=(DWORD)len && read_all(f,data,size)==1;
        len=size;
    }
    CloseHandle(f);
    if(saving){
        ok=ok && MoveFileExW(temp,name,MOVEFILE_REPLACE_EXISTING);
        if(!ok)DeleteFileW(temp);
    }
    return ok?len:0;
}
static void stretch(HDC dc)
{
    RECT r;
    GetClientRect(window,&r);
    int w=r.right,h=r.bottom;
    if(w*3>h*4)w=h*4/3;
    else h=w*3/4;
    if(w && h) {
        int n=StretchDIBits(dc,(r.right-w)/2,(r.bottom-h)/2,w,h,0,0,WIDTH,HEIGHT,
                        rgb,&bitmap,DIB_RGB_COLORS,SRCCOPY);
        if(n && n!=GDI_ERROR) shown++;
    }
}
void toggle_fullscreen(void)
{
    if(!window)return;
    if(!fullscreen) GetWindowRect(window,&normal);
    fullscreen^=1;
    RECT r=normal;
    if(fullscreen){
        MONITORINFO info={sizeof(info)};
        GetMonitorInfoA(MonitorFromWindow(window,MONITOR_DEFAULTTONEAREST),&info);
        r=info.rcMonitor;
    }
    SetWindowLongA(window,GWL_STYLE,(fullscreen?WS_POPUP:win_style)|(testing?0:WS_VISIBLE));
    SetWindowPos(window,HWND_TOP,r.left,r.top,r.right-r.left,r.bottom-r.top,SWP_FRAMECHANGED);
    InvalidateRect(window,NULL,TRUE);
}
static u32 held,tapped;
static int focused,captured,turning;
static u8 keys[256];
static const u8 keymap[]={'W','S',VK_LEFT,VK_RIGHT,'A','D',VK_SHIFT,VK_CONTROL,'E',
    VK_TAB,VK_ESCAPE,VK_RETURN,'1','2','3','4','5',VK_F6,VK_F9,VK_F7,VK_F1,'R',VK_F11,
    VK_F8,VK_OEM_PLUS,VK_OEM_MINUS,'P'};
static void key(unsigned v,int down)
{
    if(v>=256)return;
    keys[v]=down;
    u32 b=0;
    for(int i=0;i<(int)sizeof(keymap);i++)if(keys[keymap[i]])b|=1u<<i;
    if(keys[VK_UP])b|=UP;
    if(keys[VK_DOWN])b|=DOWN;
    if(keys[VK_SPACE]||keys[VK_RBUTTON])b|=USE;
    if(keys[VK_LBUTTON])b|=FIRE;
    if(keys[VK_ADD])b|=PLUS;
    if(keys[VK_SUBTRACT])b|=MINUS;
    tapped|=b&~held;
    held=b;
}
static void capture(int on)
{
    if(captured!=on) {
        captured=on;
        ShowCursor(!on);
        if(on)SetCapture(window);else ReleaseCapture();
    }
}
static LRESULT CALLBACK proc(HWND w,UINT m,WPARAM a,LPARAM b)
{
    static u32 code;
    switch(m){
    case WM_SETFOCUS:focused=1;break;
    case WM_KILLFOCUS:
        focused=0;memset(keys,0,sizeof(keys));held=tapped=code=0;
        capture(0);break;
    case WM_KEYDOWN:case WM_KEYUP:key(a,m==WM_KEYDOWN);return 0;
    case WM_CHAR:
        code=((code<<5)|(a&31))&0x1ffffff;
        if(code==((9<<20)|(4<<15)|(4<<10)|(17<<5)|4)) tapped|=GOD;
        if(code==((9<<20)|(4<<15)|(11<<10)|(6<<5)|1)) tapped|=ARSENAL;
        return 0;
    case WM_LBUTTONDOWN:case WM_LBUTTONUP:key(VK_LBUTTON,m==WM_LBUTTONDOWN);return 0;
    case WM_RBUTTONDOWN:case WM_RBUTTONUP:key(VK_RBUTTON,m==WM_RBUTTONDOWN);return 0;
    case WM_CLOSE:quit_now=1;return 0;
    case WM_PAINT:{
        PAINTSTRUCT paint;
        HDC dc=BeginPaint(w,&paint);
        if(window)stretch(dc);
        EndPaint(w,&paint);
        return 0;
    }}
    return DefWindowProcA(w,m,a,b);
}
static Input controls(void)
{
    u32 b=held|tapped;
    b=(b&~(ONE|TWO|THREE|FOUR|FIVE))|(tapped&(ONE|TWO|THREE|FOUR|FIVE));
    tapped=0;
    int fast=!!(b&RUN);
    int d=!!(b&LEFT)-!!(b&RIGHT);
    turning=d?turning+1:0;
    int turn=d*(turning<6?320:(fast?1280:640));
    if(mouse_on && !testing && !menuactive && !paused && !scene && focused && !IsIconic(window)) {
        RECT r;
        POINT center,pos;
        GetClientRect(window,&r);
        center.x=r.right/2;center.y=r.bottom/2;
        ClientToScreen(window,&center);
        if(captured && GetCursorPos(&pos))turn+=24*(center.x-pos.x);
        capture(1);SetCursorPos(center.x,center.y);
    } else capture(0);
    int f=!!(b&UP)-!!(b&DOWN),s=!!(b&STRAFE_R)-!!(b&STRAFE_L);
    return (Input){f*(fast?50:25),s*(fast?40:24),turn,b};
}

enum { BUFFERS=6 };
static WAVEHDR headers[BUFFERS];
static s16 blocks[BUFFERS][SAMPLES];
static int submitted;
void midi_out(u32 msg)
{
    if(!midi)return;
    if(!msg)midiOutReset(midi);
    else if(!testing)midiOutShortMsg(midi,msg);
}
static void output_audio(void)
{
    if(!wave)return;
    unsigned i=submitted%BUFFERS;
    WAVEHDR *h=headers+i;
    if(h->dwFlags&WHDR_INQUEUE)return;
    if(!testing)memcpy(blocks[i],pcm,sizeof(pcm));
    if(waveOutWrite(wave,h,sizeof(*h))==0)submitted++;
}
static void open_audio(void)
{
    WAVEFORMATEX fmt={WAVE_FORMAT_PCM,1,11025,22050,2,16,0};
    if(waveOutOpen(&wave,WAVE_MAPPER,&fmt,0,0,CALLBACK_NULL)==0) {
        for(int i=0;i<BUFFERS;i++){
            WAVEHDR *h=headers+i;
            h->lpData=(LPSTR)blocks[i];
            h->dwBufferLength=sizeof(pcm);
            waveOutPrepareHeader(wave,h,sizeof(*h));
        }
    } else wave=NULL;
    if(midiOutOpen(&midi,MIDI_MAPPER,0,0,CALLBACK_NULL)!=0)midi=NULL;
}
static void close_audio(void)
{
    if(midi){midiOutReset(midi);midiOutClose(midi);}
    if(wave) {
        waveOutReset(wave);
        for(int i=0;i<BUFFERS;i++)waveOutUnprepareHeader(wave,headers+i,sizeof(WAVEHDR));
        waveOutClose(wave);
    }
}
static void step(Input c)
{
    int stop=paused||menuactive;
    tick(c);
    if(paused||menuactive) {
        memset(pcm,0,sizeof(pcm));
        if(!stop)midi_out(0);
    } else {mix();music_step();}
}
static HANDLE create_output(const char *name)
{
    return CreateFileA(name,GENERIC_WRITE,0,NULL,CREATE_ALWAYS,0,NULL);
}
static void send_test_keys(int i)
{
    if(i==0)PostMessageA(window,WM_KEYDOWN,'W',0);
    if(i==17)PostMessageA(window,WM_LBUTTONDOWN,0,0);
    if(i==35)PostMessageA(window,WM_KEYUP,'W',0);
    if(i==42)PostMessageA(window,WM_LBUTTONUP,0,0);
    if(i==50)PostMessageA(window,WM_KEYDOWN,VK_RIGHT,0);
    if(i==56)PostMessageA(window,WM_KEYUP,VK_RIGHT,0);
}
static int play(void)
{
    static const char cls[]="E1Chocolate";
    WNDCLASSA c={CS_HREDRAW|CS_VREDRAW,proc,0,0,instance,LoadIconA(instance,MAKEINTRESOURCEA(1)),
        LoadCursorA(NULL,IDC_ARROW),(HBRUSH)GetStockObject(BLACK_BRUSH),NULL,cls};
    if(!RegisterClassA(&c))return 11;
    RECT r={0,0,960,720};
    AdjustWindowRect(&r,win_style,FALSE);
    window=CreateWindowExA(0,cls,"Chocolate Doom  -  Knee-Deep in the Dead",win_style,
          CW_USEDEFAULT,CW_USEDEFAULT,r.right-r.left,r.bottom-r.top,NULL,NULL,instance,NULL);
    if(!window)return 12;
    if(!testing) ShowWindow(window,SW_SHOW);
    open_audio();
    init_game(1,2);
    timeBeginPeriod(1);
    DWORD last=timeGetTime();
    int debt=1000,frames=0;
    while(!quit_now) {
        MSG m;
        if(testing)send_test_keys(frames);
        while(PeekMessageA(&m,NULL,0,0,PM_REMOVE)) {
            TranslateMessage(&m);
            DispatchMessageA(&m);
        }
        if(quit_now)break;
        DWORD now=timeGetTime(),elapsed=now-last;
        last=now;
        debt+=35*(elapsed>100?100:elapsed);
        if(debt<1000){Sleep(1);continue;}
        debt-=1000;
        step(controls());
        output_audio();
        draw();overlays();rgb_frame(rgb);
        HDC dc=GetDC(window);
        stretch(dc);
        ReleaseDC(window,dc);
        frames++;
        if(testing && frames==70)break;
    }
    timeEndPeriod(1);
    capture(0);
    close_audio();
    DestroyWindow(window);
    if(testing) {
        int report[NFIELDS+5];
        get_status(report);
        report[NFIELDS]=frames;report[NFIELDS+1]=shown;report[NFIELDS+2]=submitted;
        report[NFIELDS+3]=!!wave;report[NFIELDS+4]=!!midi;
        HANDLE f=create_output("window.bin");
        if(!write_all(f,report,sizeof(report)))return 13;
        CloseHandle(f);
        if(frames!=70||shown<70||report[14]>=50||report[2]!=70)return 14;
    }
    return 0;
}
static int stream(int files)
{
    HANDLE f=files?CreateFileA("controls.bin",GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,0,NULL):
                   GetStdHandle(STD_INPUT_HANDLE);
    HANDLE g=files?create_output("capture.bin"):GetStdHandle(STD_OUTPUT_HANDLE);
    int spec[3],status[NFIELDS],r;
    if(read_all(f,spec,sizeof(spec))!=1 || (spec[0]!=0x31493145 && spec[0]!=0x31443145))return 20;
    init_game(spec[1],spec[2]);
    Input c;
    while((r=read_all(f,&c,sizeof(c)))==1) {
        u32 b=c.buttons;
        if(c.forward>50||c.forward< -50||c.side>50||c.side< -50)return 21;
        step(c);
        if(b&(CAP_VIEW|CAP_RGB))draw();
        get_status(status);
        if(!write_all(g,status,sizeof(status)))return 22;
        if(spec[0]==0x31443145) {
            static int detail[32768];
            int count=diagnostic_state(detail+1);
            detail[0]=count;
            if(!write_all(g,detail,4*(1+count)))return 27;
        }
        if((b&CAP_VIEW)&&!write_all(g,pixels,sizeof(pixels)))return 23;
        if((b&CAP_PCM)&&!write_all(g,pcm,sizeof(pcm)))return 24;
        if(b&CAP_RGB){
            overlays();
            rgb_frame(rgb);
            if(!write_all(g,rgb,sizeof(rgb)))return 25;
        }
    }
    return r<0?26:0;
}
static u32 digest(u32 h,const void *data,int n)
{
    const u8 *p=data;
    while(n--)h=(h^*p++)*16777619u;
    return h;
}
static int selftest(void)
{
    int v[NFIELDS];
    init_game(1,2);
    get_status(v);
    if(v[10]!=100||v[14]!=50||v[2]!=0)return 4;
    u32 h=2166136261u;
    for(int i=0;i<35;i++) {
        step((Input){25,0,0,i>=17?FIRE:0});
        h=digest(h,pcm,sizeof(pcm));
        draw();
    }
    get_status(v);
    if(h!=0xb6f165e0u)return 5;
    if(v[3]!=69200415||v[4]!=-222974830||v[14]!=49)return 6;
    if(digest(2166136261u,pixels,sizeof(pixels))!=0x51135e22u)return 7;
    return 0;
}
static int run(void)
{
    instance=GetModuleHandleA(NULL);
    HRSRC r=FindResourceA(instance,MAKEINTRESOURCEA(2),RT_RCDATA);
    if(!r||!(resource=LockResource(LoadResource(instance,r))))return 2;
    char *p=GetCommandLineA();
    if(*p=='"') {p++;while(*p&&*p!='"')p++;if(*p)p++;}
    else while(*p && *p!=' ')p++;
    while(*p==' ')p++;
    if(!lstrcmpiA(p,"-selftest"))return selftest();
    if(!lstrcmpiA(p,"-stream"))return stream(0);
    if(!lstrcmpiA(p,"-replay"))return stream(1);
    testing=!lstrcmpiA(p,"-windowtest");
    if(*p&&!testing)return 3;
    return play();
}
#ifdef USE_CRT
int main(void) {return run();}
#else
void __attribute__((used,externally_visible)) e1main(void) {ExitProcess(run());}
#endif
