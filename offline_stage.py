# © 2026 crypthoda. All rights reserved.
"""Experimental orthographic rendering of local GTA static meshes. No game runtime."""
import io,json,struct,math
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parent
def chunks(b):
    pos=0
    while pos+12<=len(b):
        tag,n,ver=struct.unpack_from("<III",b,pos)
        if not tag or n>len(b)-pos-12:break
        pos+=12;yield tag,b[pos:pos+n],ver;pos+=n
def child(b,tag):
    return next(v for k,v,_ in chunks(b) if k==tag)
def text(b):return b.split(b"\0")[0].decode("ascii","replace").lower()
def dds_image(fmt,w,h,payload):
    fourcc=struct.unpack("<I",fmt)[0]
    header=b"DDS "+struct.pack("<31I",124,0x81007,h,w,len(payload),0,1,*([0]*11),32,4,fourcc,0,0,0,0,0,0x1000,0,0,0,0)
    return np.array(Image.open(io.BytesIO(header+payload)).convert("RGBA"))
def load_txd(p):
    out={}
    b=child(p.read_bytes(),0x16)
    for tag,v,_ in chunks(b):
        if tag!=0x15:continue
        try:
            q=child(v,1);name=text(q[8:40]);w,h=struct.unpack_from("<HH",q,80);fmt=q[76:80];size=struct.unpack_from("<I",q,88)[0];payload=q[92:92+size]
            if not (0<w<=2048 and 0<h<=2048 and len(payload)==size):continue
            if fmt in (b"DXT1",b"DXT3",b"DXT5"):out[name]=dds_image(fmt,w,h,payload)
            elif size==w*h*4:out[name]=np.frombuffer(payload,np.uint8).reshape(h,w,4)[:,:,[2,1,0,3]].copy()
        except (ValueError,StopIteration,struct.error,OSError):continue
    return out
def load_geometry(g):
    b=child(g,1);flags,nt,nv,nm=struct.unpack_from("<4I",b)
    if flags&0x01000000 or not(0<nv<=65535 and 0<nt<=500000 and nm>=1):raise ValueError("unsupported geometry")
    pos=16;pre=None
    if flags&8:pre=np.frombuffer(b,dtype=np.uint8,count=nv*4,offset=pos).reshape(nv,4);pos+=nv*4
    nu=(flags>>16)&255
    if not nu:nu=2 if flags&128 else 1 if flags&4 else 0
    uv=None
    if nu:
        uv=np.frombuffer(b,dtype="<f4",count=nv*2,offset=pos).reshape(nv,2)
        pos+=nu*nv*8
    tris=np.frombuffer(b,dtype="<u2",count=nt*4,offset=pos).reshape(nt,4);pos+=nt*8
    # standard RW triangle fields: vertex2, vertex1, material, vertex3.
    idx=tris[:,[1,0,3]].astype(np.int32);mats=tris[:,2].astype(np.int32)
    pos+=16
    hasv,hasn=struct.unpack_from("<II",b,pos);pos+=8
    if not hasv:raise ValueError("no vertices")
    verts=np.frombuffer(b,dtype="<f4",count=nv*3,offset=pos).reshape(nv,3).astype(float)
    if np.max(idx)>=nv:raise ValueError("bad face index")
    materials=[]
    try:
        for t,mat,_ in chunks(child(g,8)):
            if t!=7:continue
            ms=child(mat,1);rgba=tuple(ms[4:8]) if len(ms)>=8 else (180,180,180,255)
            name=None
            try:name=text(child(child(mat,6),2))
            except StopIteration:pass
            materials.append((name,rgba))
    except StopIteration:pass
    return verts,uv,pre,idx,mats,materials
def read_dff(path):
    cl=child(path.read_bytes(),0x10);geos=[load_geometry(g) for k,g,_ in chunks(child(cl,0x1a)) if k==0xf]
    frames=[]
    try:
        f=child(child(cl,0xe),1);n=struct.unpack_from("<I",f)[0]
        for i in range(n):
            off=4+i*56;v=struct.unpack_from("<12fiI",f,off);mat=np.array(v[:9]).reshape(3,3);pos=np.array(v[9:12]);parent=v[12]
            if parent>=0 and parent<len(frames):
                pm,pp=frames[parent];pos=pos@pm+pp;mat=mat@pm
            frames.append((mat,pos))
    except (StopIteration,struct.error):pass
    result=[]
    for k,a,_ in chunks(cl):
        if k!=0x14:continue
        try:fr,gi,*_=struct.unpack_from("<4I",child(a,1));g=geos[gi]
        except (IndexError,struct.error,StopIteration):continue
        if fr<len(frames):
            mat,pos=frames[fr];result.append((g[0]@mat+pos,*g[1:]))
        else:result.append(g)
    return result or geos
def rotation(q):
    x,y,z,w=q;n=x*x+y*y+z*z+w*w
    if n<1e-8:return np.eye(3)
    s=2/n
    return np.array([[1-s*(y*y+z*z),s*(x*y-z*w),s*(x*z+y*w)],[s*(x*y+z*w),1-s*(x*x+z*z),s*(y*z-x*w)],[s*(x*z-y*w),s*(y*z+x*w),1-s*(x*x+y*y)]])
def render(cache,center,extent=64.,size=1024):
    cx,cy=center;scale=size/extent
    zbuf=np.full((size,size),-np.inf,dtype=np.float32);rgb=np.zeros((size,size,4),dtype=np.uint8)
    dffs={};txds={};triangles=0;textri=0;used=set();skips=[];untextured=set()
    placements=json.loads((cache/"placements.json").read_text())["placements"]
    for row in placements:
        mesh,txd=row["mesh"],row["txd"]
        if mesh not in dffs:
            try:dffs[mesh]=read_dff(cache/(mesh+".dff"))
            except (ValueError,StopIteration,struct.error,IndexError,OSError) as exc:dffs[mesh]=[];skips.append((mesh,str(exc)))
        if txd not in txds:
            try:txds[txd]=load_txd(cache/(txd+".txd"))
            except (OSError,ValueError,StopIteration):txds[txd]={}
        for v,uv,pre,idx,mats,materials in dffs[mesh]:
            verts=v@rotation(row["q"]).T+np.array([row["x"],row["y"],row["z"]])
            p=np.empty_like(verts);p[:,0]=(verts[:,0]-cx)*scale+size/2;p[:,1]=(cy-verts[:,1])*scale+size/2;p[:,2]=verts[:,2]
            for t,matid in zip(idx,mats):
                a,b,c=p[t];lo=np.floor(np.min([a[:2],b[:2],c[:2]],axis=0)).astype(int);hi=np.ceil(np.max([a[:2],b[:2],c[:2]],axis=0)).astype(int)
                lx,ly=max(0,lo[0]),max(0,lo[1]);hx,hy=min(size-1,hi[0]),min(size-1,hi[1])
                if hx<lx or hy<ly:continue
                den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
                if abs(den)<1e-7:continue
                yy,xx=np.mgrid[ly:hy+1,lx:hx+1];xx=xx+.5;yy=yy+.5
                wa=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
                wb=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den;wc=1-wa-wb
                z=wa*a[2]+wb*b[2]+wc*c[2];zb=zbuf[ly:hy+1,lx:hx+1]
                mask=(wa>=-1e-5)&(wb>=-1e-5)&(wc>=-1e-5)&(z>zb+1e-4)
                if not mask.any():continue
                weights=np.stack((wa[mask],wb[mask],wc[mask]),axis=1)
                name,rgba=materials[matid] if matid<len(materials) else (None,(160,155,140,255))
                texture=txds[txd].get(name)
                if texture is None and name:
                    # Some materials refer to an imported parent dictionary.
                    texture=next((d[name] for d in txds.values() if name in d),None)
                if texture is not None and uv is not None:
                    coords=weights@uv[t];th,tw=texture.shape[:2];u=np.floor((coords[:,0]%1)*tw).astype(int);vt=np.floor((coords[:,1]%1)*th).astype(int)
                    colors=texture[vt,u].copy();textri+=1
                else:
                    colors=np.tile(np.array(rgba,dtype=np.uint8),(len(weights),1))
                    if name:untextured.add(name)
                if pre is not None:
                    light=(weights@pre[t,:3])/255.;colors[:,:3]=(colors[:,:3]*(.55+.45*light)).clip(0,255).astype(np.uint8)
                keep=colors[:,3]>127
                inds=np.flatnonzero(mask);inds=inds[keep]
                if not len(inds):continue
                iy,ix=np.unravel_index(inds,mask.shape);rgb[ly+iy,lx+ix]=colors[keep];rgb[ly+iy,lx+ix,3]=255;zbuf[ly+iy,lx+ix]=z[iy,ix];triangles+=1;used.add(mesh)
    coverage=float(np.isfinite(zbuf).mean());centerz=float(zbuf[size//2,size//2])
    if not math.isfinite(centerz):centerz=None
    return Image.fromarray(rgb),{"x":cx,"y":cy,"extent":extent,"width":size,"height":size,"pixelsPerUnit":scale,"originX":size/2,"originY":size/2,"coverage":coverage,"centerZ":centerz,"objects":len(used),"triangles":triangles,"texturedTriangles":textri,"skippedModels":skips,"missingTextures":sorted(untextured)}
def cache_path(x,y):
    from worldmap import world_to_pixel
    if type(x) not in (int,float) or type(y) not in (int,float):raise ValueError("invalid point")
    world_to_pixel(x,y)
    return ROOT/"offline-assets"/f"{x:.3f}_{y:.3f}"
def cached_preview(x,y):
    cache=cache_path(x,y);p=cache/"preview.json";im=cache/"preview.png"
    if not p.is_file() or not im.is_file():return None
    d=json.loads(p.read_text())
    if (d.get("x"),d.get("y"))!=(x,y):return None
    return d
def preview_for(x,y):
    d=cached_preview(x,y)
    if d:return d
    cache=cache_path(x,y)
    if not (cache/"placements.json").is_file():
        from extract_stage_assets import extract
        cache=extract(x,y)
    image,d=render(cache,(x,y))
    if d["coverage"]<0.05:raise ValueError("No matching render geometry")
    temp=cache/"preview.tmp.png";image.save(temp);temp.replace(cache/"preview.png")
    temp=cache/"preview.tmp.json";temp.write_text(json.dumps(d,indent=2));temp.replace(cache/"preview.json")
    return d
if __name__=="__main__":
    d=json.loads((ROOT/"location.json").read_text());x,y=d["x"],d["y"];cache=ROOT/"offline-assets"/f"{x:.3f}_{y:.3f}"
    image,meta=render(cache,(x,y));image.save(ROOT/"offline-stage.png");(ROOT/"offline-stage.json").write_text(json.dumps(meta,indent=2));print(json.dumps(meta,ensure_ascii=False))
