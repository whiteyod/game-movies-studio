# © 2026 crypthoda. All rights reserved.
"""Temporary location scout. Does not alter the saved scene."""
import json,struct
from pathlib import Path
from worldmap import world_to_pixel
ROOT=Path(__file__).resolve().parent
def compile_probe(x,y):
    if type(x) not in (int,float) or type(y) not in (int,float):raise ValueError("invalid point")
    world_to_pixel(x,y)
    x,y=float(x),float(y)
    if max(abs(x),abs(y))>2980:raise ValueError("choose a point inside the map")
    b=bytearray()
    def e(op,*args):
        b.extend(struct.pack("<H",op))
        for a in args:
            if isinstance(a,int): b.extend(struct.pack("<Bi",1,a))
            elif isinstance(a,float): b.extend(struct.pack("<Bf",6,a))
            elif a.startswith("@"): b.extend(struct.pack("<BH",3,int(a[1:])))
            else:raise ValueError(a)
    e(0x16a,0,0);e(0x4bb,0)
    e(0x04e4,x,y);e(0x03cb,x,y,100.0)
    e(0x02ce,x,y,1000.0,"@4")
    e(0x0087,"@5","@4");e(0x000b,"@5",1.0)
    e(0x53,0,x,y,"@5","@0")
    e(0x1f5,"@0","@1");e(0x70d,"@0");e(0x1b4,"@0",0);e(0x337,"@1",0);e(0x4d7,"@1",1)
    e(0xc0,12,0);e(0x1b6,1);e(0x826,0);e(0x581,0);e(0x3de,0.0);e(0x1eb,0.0)
    e(0x247,20);e(0x38b);e(1,800)
    # A stationary marker at exactly the selected horizontal position.
    e(0x9a,4,20,x,y,"@5","@2");e(0x4d7,"@2",1)
    # Place a map blip at the marker's actual reported position.
    e(0x00a0,"@2","@8","@9","@10")
    e(0x018a,"@8","@9","@10","@11");e(0x018b,"@11",2)
    # Ground-aware camera positions; a hillside may need a higher shot.
    def shot(dx,dy,height,aim):
        cx,cy=x+float(dx),y+float(dy)
        if abs(dx)<0.05 and abs(dy)<0.05:e(0x0087,"@6","@4")
        else:e(0x02ce,cx,cy,1000.0,"@6")
        e(0x000b,"@6",float(height))
        e(0x15f,cx,cy,"@6",0.0,0.0,0.0);e(0x160,x,y,aim,2)
    loop=len(b)
    shot(0,-0.02,28,"@4");e(1,500);e(0x16a,250,1);e(1,5000)
    shot(-9,-12,4,"@5");e(1,6000)
    shot(12,9,5,"@5");e(1,6000)
    shot(0,-0.02,115,"@4");e(1,6000)
    e(2,55976+loop)
    return bytes(b)
if __name__=="__main__":
    d=json.loads((ROOT/"location.json").read_text())
    data=compile_probe(d["x"],d["y"])
    (ROOT/"location-probe.bin").write_bytes(data)
    print("Probe compiled",len(data),"bytes for",d["x"],d["y"])
