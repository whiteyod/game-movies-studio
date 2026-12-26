# © 2026 crypthoda. All rights reserved.
"""Build only original SA mission instructions for a standalone conversation."""
import struct
from pathlib import Path
buf = bytearray()
def emit(op,*args):
    buf.extend(struct.pack('<H',op))
    for arg in args:
        if isinstance(arg,int): buf.extend(struct.pack('<Bi',1,arg))
        elif isinstance(arg,float): buf.extend(struct.pack('<Bf',6,arg))
        elif arg.startswith('@'): buf.extend(struct.pack('<BH',3,int(arg[1:])))
        else: buf.extend(bytes([14,len(arg)])+arg.encode('ascii'))
x,y,z=2495.,-1681.5,13.5
emit(0x16a,0,0)
emit(0x4bb,0)
emit(0x04e4,x,y)
emit(0x03cb,x,y,z)
emit(0x53,0,x,y-6.,z,'@0')
emit(0x1f5,'@0','@1')
emit(0x70d,'@0')
emit(0x1b4,'@0',0)
emit(0x337,'@1',0)
emit(0x4d7,'@1',1)
header=bytes(buf)
def build(file):
    buf[:] = header
    rows = [(n,s.split('#')[0].split()) for n,s in enumerate(file.read_text().splitlines(),1) if s.split('#')[0].strip()]
    if [r[0] for _,r in rows[:4]] != ['actors','time','start','start']:
        raise ValueError('Keep the first four setup lines.')
    a,b=map(int,rows[0][1][1:])
    h,m=map(int,rows[1][1][1:])
    if not {a,b} <= {7,20,23,46,60} or not (0<=h<24 and 0<=m<60):
        raise ValueError('Check actor IDs and time.')
    emit(0xc0,h,m)
    emit(0x1b6,1)
    emit(0x826,0)
    emit(0x581,0)
    emit(0x3de,0.)
    emit(0x1eb,0.)
    emit(0x247,a)
    emit(0x247,b)
    emit(0x38b)
    emit(1,800)
    emit(0x395,x,y,z,4.,1)
    actors={'A':'@2','B':'@3'}
    starts=[]
    import math
    for (_,r),name,model in zip(rows[2:4],actors,[a,b]):
        if r[1]!=name: raise ValueError('Use start A then start B')
        dx,dy,angle=map(float,r[2:])
        if not (abs(dx)<=12 and abs(dy)<=12 and 0<=angle<=360): raise ValueError('Check start')
        actor=actors[name]
        starts.append((actor,dx,dy,angle))
        emit(0x9a,4,model,x+dx,y+dy,z,actor)
    loop=len(buf)
    for actor,dx,dy,angle in starts:
        emit(0x792,actor)
        emit(0xa1,actor,x+dx,y+dy,z)
        emit(0x173,actor,angle)
    if [r[0] for _,r in rows[4:6]]!=['camera','show']: raise ValueError('Start with camera and show')
    for n,(op,*args) in rows[4:]:
        try:
            if op in ('camera','walk'):
                vals=list(map(float,args if op=='camera' else args[1:]))
                if any(not math.isfinite(v) or abs(v)>20 for v in vals): raise ValueError()
            if op in ('talk','look','wait'):
                ms=int(args[-1])
                if not 1<=ms<=60000: raise ValueError()
            if op=='camera':
                cx,cy,cz,tx,ty,tz=vals
                if (cx,cy,cz)==(tx,ty,tz): raise ValueError()
                emit(0x15f,x+cx,y+cy,z+cz,0.,0.,0.)
                emit(0x160,x+tx,y+ty,z+tz,2)
            elif op=='show' and not args:
                emit(1,520)
                emit(0x16a,200,1)
            elif op=='wait' and len(args)==1: emit(1,ms)
            elif op=='walk':
                dx,dy=vals
                emit(0x5d3,actors[args[0]],x+dx,y+dy,z,4,8500)
            elif op in ('look','face','talk') and len(args)==(2 if op=='face' else 3):
                p,q=map(actors.get,args[:2])
                if not p or not q or p==q: raise ValueError()
                if op=='face': emit(0x639,p,q)
                elif op=='look': emit(0x5bf,p,q,ms)
                else:
                    emit(0x5bf,q,p,ms+230)
                    emit(0x605,p,'IDLE_chat','PED',4.,1,0,0,0,ms)
                    emit(1,ms+200)
            else: raise ValueError()
        except (ValueError,KeyError,IndexError):
            raise ValueError(f'Check line {n}: {op} {" ".join(args)}') from None
    emit(0x16a,260,0)
    emit(1,420)
    emit(2,55976+loop)
    if len(buf)>8192: raise ValueError('Scene too long')
    return bytes(buf)
