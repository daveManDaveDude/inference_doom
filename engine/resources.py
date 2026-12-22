# SPDX-License-Identifier: GPL-2.0-or-later
"""Convert the WAD status face into the four DIBs described in native/resources.hex."""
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
