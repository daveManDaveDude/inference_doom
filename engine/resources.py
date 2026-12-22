# SPDX-License-Identifier: GPL-2.0-or-later
"""Pack the WAD status face as PE icon resources without a resource compiler."""
import struct


def icon_pixels(assets, size):
    width, height, _, _, columns = assets.patch('STFEVL0')
    palette = assets.wad['PLAYPAL']
    # A 32-bit icon is a bottom-up DIB followed by a DWORD-aligned AND mask.
    mask_width = (size+31)//32*4
    mask = bytearray(mask_width*size)
    pixels = bytearray()
    for row in range(size):
        y = height-1-(2*row+1)*height//(size*2)
        for col in range(size):
            x = ((2*col+1-size)*height + width*size)//(2*size)
            color = columns[x][y] if 0 <= x < width else 256
            if color == 256:
                mask[row*mask_width+col//8] |= 128 >> (col%8)
                pixels.extend(bytes(4))
            else:
                r,g,b = palette[color*3:color*3+3]
                pixels.extend([b,g,r,255])
    dib = struct.pack('<IiiHH6I',40,size,2*size,1,32,0,len(pixels),0,0,0,0)
    return dib + pixels + mask


def icons(assets):
    # Resource tree: type (RT_ICON / RT_GROUP_ICON), numeric ID, language.
    sizes = [16,32,48,64]
    group = bytearray(struct.pack('<HHH',0,1,len(sizes)))
    images = {}
    for number,size in enumerate(sizes,1):
        pixels = icon_pixels(assets,size)
        images[number] = {0:pixels}
        group.extend(struct.pack('<4BHHIH',size,size,0,0,1,32,len(pixels),number))
    return {3:images,14:{1:{0:group}}}


def pack(tree, base_rva):
    data = bytearray()
    payloads = []

    def directory(entries):
        here = len(data)
        data.extend(struct.pack('<IIHHHH',0,0,0,0,0,len(entries)))
        data.extend(bytes(8*len(entries)))
        for i,(key,child) in enumerate(sorted(entries.items())):
            if isinstance(child,dict):
                pos = directory(child) | 0x80000000
            else:
                pos = len(data)
                payloads.append((pos,child))
                data.extend(bytes(16))
            struct.pack_into('<II',data,here+16+8*i,key,pos)
        return here

    directory(tree)
    for pos,pixels in payloads:
        struct.pack_into('<4I',data,pos,base_rva+len(data),len(pixels),0,0)
        data.extend(pixels)
        data.extend(bytes(-len(data)%4))
    return data
