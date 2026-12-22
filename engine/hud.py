# SPDX-License-Identifier: GPL-2.0-or-later
"""Status bar, psprites, intermission screens and in-game menu."""
from .layout import *


def emit(assets):
    def picture(name,x,y):
        mov(a,assets.pic(name) if isinstance(name,str) else name)
        mov(c,x); mov(d,y); call('blit')

    def text(label,x,y):
        mov(si,string(label.upper()) if isinstance(label,str) else label)
        mov(c,x); mov(d,y); call('text')

    fonts = table(*(assets.pic('STCFN%03d'%i) if 'STCFN%03d'%i in assets.wad else 0 for i in range(128)))
    fn('text')
    pushad()
    mark('letter')
    u8(a,m(si)); inc(si); test(a,a); j('z','done')
    band(a,127); mov(a,at(fonts,a)); test(a,a); j('z','space')
    call('blit'); add(c,m(a,Pic.width)); jmp('letter')
    mark('space')
    add(c,4); jmp('letter')
    mark('done')
    popad(); ret()

    for name,prefix,w in [('number','STTNUM',14),('small','STYSNUM',4),('stat','WINUM',11)]:
        digits = table(*(assets.pic(prefix+str(i)) for i in range(10)))
        fn(name)
        pushad(); mov(b,10); mov(si,d)
        mark('digit')
        xor(d,d); div(b); push(a); mov(a,at(digits,d)); mov(d,si)
        sub(c,w); call('blit'); pop(a); test(a,a); j('nz','digit')
        popad(); ret()

    def number(value,x,y,name='number'):
        if value != a:
            mov(a,value)
        mov(c,x); mov(d,y); call(name)

    fn('status')
    picture('STBAR',0,168); picture('STARMS',104,168)
    mov(b,weapon); mov(b,at(assets.ammo_for,b)); test(b,b); j('z','skip')
    number(m(b),44,171)
    mark('skip')
    number(hp,90,171); picture('STTPRCNT',90,171)
    number(armor,221,171); picture('STTPRCNT',221,171)
    for i,y in enumerate([173,179,185,191]):
        number(ammo+4*i,288,y,'small')
        number(maximum+4*i,314,y,'small')
    for i in range(6):
        mov(b,assets.pic('STGNUM'+str(i+2)))
        if i < 4:  # Slot 6 is plasma on the status bar. The saw shares slot 1.
            draw = unique()
            test(weapons,1<<(i+2)); j('z',draw)
            mov(b,assets.pic('STYSNUM'+str(i+2)))
            mark(draw)
        picture(b,111+i%3*12,172+i//3*10)
    for i in range(3):
        skip = unique()
        test(keys,1<<i); j('z',skip); picture('STKEYS%d'%i,239,171+i*10); mark(skip)
    faces = table(*(assets.pic(f'STF{key}') for i in range(5)
                    for key in [f'ST{i}0',f'ST{i}1',f'ST{i}2',f'OUCH{i}',f'EVL{i}',f'KILL{i}']))
    mov(b,assets.pic('STFGOD0')); cmp(god,0); j('ne','face')
    mov(b,assets.pic('STFDEAD0')); cmp(hp,0); j('le','face')
    mov(a,100); sub(a,hp); j('ns','pain'); xor(a,a)
    mark('pain')
    xor(d,d); mov(c,20); div(c); mul(a,6)
    mov(b,tic); shr(b,4); band(b,3); cmp(b,3); j('ne','regular'); xor(b,b)
    mark('regular')
    cmp(shotcount,4); j('l','smile'); mov(b,5)
    mark('smile')
    cmp(face_time,0); j('le','ouch'); mov(b,4)
    mark('ouch')
    cmp(hurt,0); j('le','choose'); mov(b,3)
    mark('choose')
    add(a,b); mov(b,at(faces,a))
    mark('face')
    picture(b,143,168)
    ret()

    fn('gun')
    mov(fuzz_gun,1)
    cmp(invisible,128); j('g','draw')
    test(invisible,8); j('nz','draw')
    mov(fuzz_gun,0)
    mark('draw')
    mov(a,tic); mul(a,205); band(a,8191)
    fm(0,at(COSINE,a)); fmul(0,bob); ftoi(c,0)
    band(a,4095); fm(0,at(SINE,a)); fmul(0,bob); ftoi(d,0); add(d,gunoffset)
    mov(a,gunframe); mov(a,m(a,Frame.pics)); mov(a,m(a)); call('blit')
    mov(a,flashframe); test(a,a); j('z','done')
    mov(a,m(a,Frame.pics)); mov(a,m(a)); call('blit')
    mark('done')
    mov(fuzz_gun,0); ret()

    levels = table(0,*(string(assets.msg[f'HUSTR_E1M{i}'].upper()) for i in range(1,10)))
    fn('render')
    cmp(mode,0); j('ne','inter')
    cmp(map_on,0); j('ne','automap')
    call('world'); call('sprites')
    cmp(hp,0); j('le','status')
    call('gun'); jmp('status')
    mark('automap')
    call('automap')
    mov(b,level); text(at(levels,b),2,157)
    mark('status')
    call('status')
    cmp(message_time,0); j('le','dead')
    text(message,2,2)
    mark('dead')
    cmp(hp,0); j('g','pause')
    text('Press use to restart',82,84)
    mark('pause')
    cmp(paused,0); j('e','menu')
    picture('M_PAUSE',126,40); jmp('menu')
    mark('inter')
    call('intermission')
    mark('menu')
    cmp(menu,0); j('z','convert')
    call('menu')
    mark('convert')
    mov(b,assets.palette)
    cmp(mode,0); j('ne','colors')
    cmp(menu,0); j('ne','colors')
    cmp(hurt,0); j('le','bonus')
    mov(a,hurt); add(a,7); shr(a,3); inc(a); mul(a,1024); add(b,a); jmp('colors')
    mark('bonus')
    cmp(bonus,0); j('le','suit')
    mov(a,bonus); shr(a,2); add(a,9); shl(a,10); add(b,a); jmp('colors')
    mark('suit')
    cmp(suit,128); j('g','green')
    test(suit,8); j('z','colors')
    mark('green')
    add(b,13*1024)
    mark('colors')
    xor(c,c)
    mark('pixel')
    u8(a,at(pixels,c,1)); mov(a,at(b,a)); mov(at(bgra,c),a)
    inc(c); cmp(c,W*H); j('b','pixel')
    ret()

    fn('menu')
    # Dim the live game using its own COLORMAP.
    xor(c,c)
    mark('dim')
    u8(a,at(pixels,c,1)); u8(a,at(assets.cmap+24*256,a,1)); byte(at(pixels,c,1),a)
    inc(c); cmp(c,W*H); j('b','dim')
    cmp(menu,2); j('e','help')
    picture('M_DOOM',99,1)
    for i,title in enumerate(['Resume','Start','Skill','Sound','Music','Controls','Quit']):
        text(title,66,65+i*14)
    mov(b,selected); text(at(levels,b),120,79)
    for bit,name in [(0,"I'm too young to die"),(1,'Hey, not too rough'),
                     (2,'Hurt me plenty'),(4,'Ultra-violence'),(NIGHTMARE,'Nightmare!')]:
        skip = unique()
        cmp(choice,bit); j('ne',skip); text(name,120,93); mark(skip)
    for field,y in [(muted,107),(music_off,121)]:
        mov(b,string('ON')); mov(a,string('OFF')); cmp(field,0); cmov('ne',b,a)
        text(b,120,y)
    mov(d,cursor); mul(d,14); add(d,59)
    picture('M_SKULL1',39,d)
    text('Arrows to choose   Enter to select',34,169)
    text('F6 Save   F9 Load   F11 Fullscreen',38,182)
    ret()
    mark('help')
    picture('M_SKULL1',95,4); text('Controls',130,10); picture('M_SKULL2',203,4)
    for row,(action,keys_) in enumerate([
            ('Forward / back','W / S or up / down'),
            ('Strafe','A / D'),
            ('Turn','Left / right'),
            ('Mouse turn','F1 to toggle'),
            ('Run','Hold Shift'),
            ('Fire','Ctrl or left click'),
            ('Use','E, Space or right click'),
            ('Weapons','1 to 5'),
            ('Automap','Tab, - / + to zoom'),
            ('Save / load','F6 / F9'),
            ('Sound / music','F7 / F8'),
            ('Pause / restart','P / R'),
            ('Fullscreen','F11')]):
        text(action,22,30+row*11); text(keys_,147,30+row*11)
    text('Esc to return to menu',81,181)
    ret()

    fn('intermission')
    cmp(mode,2); j('e','ending')
    cmp(mode,4); j('e','credits')
    picture('WIMAP0',0,0)
    # wi_stuff.c epsd0animinfo. Each location has three frames, 11 tics apart.
    anim_positions = [(224,104),(184,160),(112,136),(72,112),(88,96),
                      (64,48),(192,40),(136,16),(80,16),(64,24)]
    for i,(x,y) in enumerate(anim_positions):
        anim = table(*(assets.pic(f'WIA0{i:02d}{k:02d}') for k in range(3)))
        mov(a,intertime); add(a,(i*13)%33); xor(d,d); mov(c,11); div(c)
        xor(d,d); mov(c,3); div(c)
        picture(at(anim,d),x,y)
    cmp(mode,3); j('e','destination')
    for i in range(1,10):
        skip = unique()
        k = f'WILV0{i-1}'
        cmp(level,i); j('ne',skip); picture(k,160-assets.patch(k)[0]//2,8); mark(skip)
    picture('WIF',114,24)
    for y,name,count,total in [(56,'WIOSTK',kills,total_k),(79,'WIOSTI',items,total_i),(102,'WISCRT2',secrets,total_s)]:
        picture(name,50,y); picture('WIPCNT',250,y)
        skip = unique()
        mov(a,count); mul(a,100); xor(d,d); cmp(total,0); j('e',skip); div(total); mark(skip)
        number(a,249,y,'stat')
    # Episode 1 values from the pars array in g_game.c, in seconds.
    pars = table(0,30,75,120,90,165,180,180,30,165)

    def clock(right):
        seconds = unique()
        xor(d,d); mov(c,60); div(c); push(d)
        number(a,right-30,145,'stat'); picture('WICOLON',right-30,145); pop(a)
        cmp(a,10); j('ae',seconds)
        # Loading the leading zero's picture replaces EAX. Save the seconds.
        push(a); picture('WINUM0',right-22,145); pop(a)
        mark(seconds)
        number(a,right,145,'stat')

    picture('WITIME',16,145); picture('WIPAR',176,145)
    mov(a,tic); xor(d,d); mov(c,35); div(c); clock(144)
    mov(b,level); mov(a,at(pars,b)); clock(304)
    text('Press use to continue',78,181); ret()
    mark('destination')
    locations = [(185,164),(148,143),(69,122),(209,102),(116,89),
                 (166,55),(71,56),(135,29),(71,24)]
    for i,(x,y) in enumerate(locations):
        skip = unique()
        test(completed,1<<i); j('z',skip); picture('WISPLAT',x,y); mark(skip)
    for i,(x,y) in enumerate(locations,1):
        skip = unique()
        cmp(nextmap,i); j('ne',skip); picture('WIURH0',x,y)
        title_y = 76 if i >= 8 else 4
        picture('WIENTER',109,title_y)
        k = f'WILV0{i-1}'; picture(k,160-assets.patch(k)[0]//2,title_y+16); mark(skip)
    text('Press use to enter',86,183); ret()
    mark('credits')
    picture('CREDIT',0,0); ret()
    mark('ending')
    # F_TextWrite uses the E1M8 flat tiled behind a typewriter reveal.
    mov(di,pixels.p); xor(d,d)
    mark('row')
    mov(b,d); band(b,63); shl(b,6); add(b,assets.flat('FLOOR4_8'))
    for _ in range(5):
        mov(si,b); mov(c,16); copy32()
    inc(d); cmp(d,H); j('b','row')
    mov(si,string(assets.data['story'].upper())); mov(c,10); mov(d,10)
    mov(b,intertime); sub(b,10)
    mark('letter')
    sub(b,3); j('l','done')
    u8(a,m(si)); inc(si); test(a,a); j('z','done')
    cmp(a,10); j('e','newline')
    mov(a,at(fonts,a)); test(a,a); j('z','space')
    call('blit'); add(c,m(a,Pic.width)); jmp('letter')
    mark('newline')
    mov(c,10); add(d,11); jmp('letter')
    mark('space')
    add(c,4); jmp('letter')
    mark('done')
    ret()
