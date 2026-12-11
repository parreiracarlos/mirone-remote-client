#!/usr/bin/env python3
"""Deterministic original MIRONE controller icon. No external assets."""
from pathlib import Path
import math
import struct
import zlib

def pixel(x, y):
    # Rounded navy tile, light monitor, and cyan M-shaped trace.
    dx = max(0.0, abs(x - .5) - .35)
    dy = max(0.0, abs(y - .5) - .35)
    if dx*dx + dy*dy > .12*.12:
        return (0, 0, 0, 0)
    color = (22, 46, 76, 255)
    if .17 <= x <= .83 and .20 <= y <= .67:
        if x <= .22 or x >= .78 or y <= .25 or y >= .62:
            color = (245, 249, 253, 255)
    if (.46 <= x <= .54 and .67 <= y <= .77) or (.33 <= x <= .67 and .77 <= y <= .81):
        color = (245, 249, 253, 255)
    points = [(0.30,.53),(.30,.34),(.50,.48),(.70,.34),(.70,.53)]
    for (a,b),(c,d) in zip(points,points[1:]):
        t = min(1,max(0,((x-a)*(c-a)+(y-b)*(d-b))/((c-a)**2+(d-b)**2)))
        if (x-a-t*(c-a))**2+(y-b-t*(d-b))**2 <= .027**2:
            color = (56, 205, 230, 255)
    return color

def rgba(n):
    rows = []
    for y in range(n):
        row = bytearray()
        for x in range(n):
            samples = [pixel((x+(a+.5)/3)/n,(y+(b+.5)/3)/n)
                       for a in range(3) for b in range(3)]
            row.extend(round(sum(v[i] for v in samples)/9) for i in range(4))
        rows.append(bytes(row))
    return rows

def chunk(name, data):
    return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data)&0xffffffff)

def png(n, rows):
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack(">IIBBBBB",n,n,8,6,0,0,0))
            +chunk(b'IDAT',zlib.compress(b''.join(b'\0'+r for r in rows),9))+chunk(b'IEND',b''))

def dib(n, rows):
    pixels = b''.join(bytes(v for i in range(0,len(row),4)
                     for v in (row[i+2],row[i+1],row[i],row[i+3])) for row in reversed(rows))
    stride = ((n+31)//32)*4
    masks = []
    for row in reversed(rows):
        mask = bytearray(stride)
        for x in range(n):
            if row[x*4+3] == 0:
                mask[x//8] |= 1 << (7-x%8)
        masks.append(bytes(mask))
    return struct.pack("<IiiHHIIiiII",40,n,n*2,1,32,0,len(pixels),0,0,0,0)+pixels+b''.join(masks)

sizes = (16,24,32,48,64,128,256)
images = []
for n in sizes:
    rows = rgba(n)
    images.append(png(n,rows) if n==256 else dib(n,rows))
    if n==256:
        Path("flutter/assets/icon.png").write_bytes(png(n,rows))
offset = 6+16*len(sizes)
header = struct.pack("<HHH",0,1,len(sizes))
for n,data in zip(sizes,images):
    header += struct.pack("<BBBBHHII",n%256,n%256,0,0,1,32,len(data),offset)
    offset += len(data)
ico = header+b''.join(images)
for path in ("res/icon.ico","flutter/windows/runner/resources/app_icon.ico"):
    Path(path).write_bytes(ico)
print("Created original navy/cyan MIRONE icon.")
