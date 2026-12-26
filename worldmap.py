# © 2026 crypthoda. All rights reserved.
"""Extract only local radar textures; reconstruct the 12×12 map without dependencies."""
import math, struct, zlib, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
TILE=128; GRID=12; PIXELS=TILE*GRID; WORLD_MIN=-3000; WORLD_MAX=3000; SPAN=6000
# Mapping: gta-reversed Radar.cpp; MTA gps/linedrawer.lua (tile 500 world units).
def world_to_pixel(x,y):
    if not(math.isfinite(x) and math.isfinite(y) and WORLD_MIN<=x<=WORLD_MAX and WORLD_MIN<=y<=WORLD_MAX):
        raise ValueError("outside world map")
    return ((x-WORLD_MIN)*PIXELS/SPAN,(WORLD_MAX-y)*PIXELS/SPAN)
def pixel_to_world(u,v):
    if not(math.isfinite(u) and math.isfinite(v) and 0<=u<=PIXELS and 0<=v<=PIXELS):
        raise ValueError("outside image")
    return (WORLD_MIN+u*SPAN/PIXELS,WORLD_MAX-v*SPAN/PIXELS)
def rgb565(i):
    return (((i>>11)&31)*255//31,((i>>5)&63)*255//63,(i&31)*255//31,255)
def decode_dxt1(data,w=TILE,h=TILE):
    if len(data)!=w*h//2 or w%4 or h%4: raise ValueError("bad DXT1 size")
    out=bytearray(w*h*4)
    for by in range(0,h,4):
        for bx in range(0,w,4):
            i=(by//4*(w//4)+bx//4)*8
            c0,c1,bits=struct.unpack_from("<HHI",data,i);a=rgb565(c0);b=rgb565(c1)
            if c0>c1:
                colors=(a,b,tuple((2*x+y)//3 for x,y in zip(a,b)),tuple((x+2*y)//3 for x,y in zip(a,b)))
            else:
                colors=(a,b,tuple((x+y)//2 for x,y in zip(a,b)),(0,0,0,0))
            for y in range(4):
                for x in range(4):
                    p=((by+y)*w+bx+x)*4
                    out[p:p+4]=bytes(colors[(bits>>(2*(y*4+x)))&3])
    return out
def png(data,w,h):
    def chunk(t,v):return struct.pack(">I",len(v))+t+v+struct.pack(">I",zlib.crc32(t+v)&0xffffffff)
    rows=b"".join(b"\0"+data[i*w*4:(i+1)*w*4] for i in range(h))
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(rows,8))+chunk(b"IEND",b"")
def assemble(raw):
    if len(raw)!=GRID*GRID*TILE*TILE//2:raise ValueError("expected exactly 144 DXT1 tiles")
    canvas=bytearray(PIXELS*PIXELS*4);size=TILE*TILE//2
    for i in range(GRID*GRID):
        tile=decode_dxt1(raw[i*size:(i+1)*size]);col=i%GRID;row=i//GRID
        for line in range(TILE):
            dst=((row*TILE+line)*PIXELS+col*TILE)*4
            canvas[dst:dst+TILE*4]=tile[line*TILE*4:(line+1)*TILE*4]
    return png(canvas,PIXELS,PIXELS)
GUEST=r'''
from pathlib import Path
import struct,re,sys
p=Path.home()/'.local/share/Steam/steamapps/common/Grand Theft Auto San Andreas/models/gta3.img'
with p.open('rb') as f:
    magic,n=struct.unpack('<4sI',f.read(8))
    if magic!=b'VER2' or not 1<=n<=100000: raise ValueError("bad IMG archive")
    entries={}
    for _ in range(n):
        off,sectors,_,name=struct.unpack('<IHH24s',f.read(32));name=name.split(b'\0')[0].decode('ascii','replace')
        if re.fullmatch(r'radar\d+\.txd',name):
            i=int(re.search(r'\d+',name).group())
            if i in entries: raise ValueError("duplicate tile")
            entries[i]=(off,sectors)
    if sorted(entries)!=list(range(144)): raise ValueError("unexpected radar tile set")
    payload=bytearray()
    for i in range(144):
        off,sectors=entries[i];f.seek(off*2048);b=f.read(sectors*2048)
        if b[128:132]!=b'DXT1' or struct.unpack_from('<HH',b,132)!=(128,128) or struct.unpack_from('<I',b,140)[0]!=8192:
            raise ValueError(f"unexpected tile format {i}")
        payload+=b[144:144+8192]
    sys.stdout.buffer.write(payload)
'''
def extract():
    ls=subprocess.check_output(['/usr/sbin/lsof','-nP','-iTCP:2222','-sTCP:LISTEN','-Fpn'],text=True);pid=next(s[1:] for s in ls.splitlines() if s.startswith('p'))
    proc=subprocess.check_output(['ps','-p',pid,'-o','comm='],text=True).strip()
    if proc!='/Applications/FX Steam Launcher.app/Contents/Resources/gvproxy' or '127.0.0.1:2222' not in ls:raise ValueError("FX is not listening locally")
    result=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','-o',f'UserKnownHostsFile={ROOT}/recordings/fx-hosts','-p','2222','steamos@127.0.0.1','python3','-'],input=GUEST.encode(),capture_output=True,check=True)
    (ROOT/'world-map.png').write_bytes(assemble(result.stdout))
    print("Map assembled:",PIXELS,PIXELS,"from",len(result.stdout)//8192,"tiles")
if __name__=="__main__":extract()
