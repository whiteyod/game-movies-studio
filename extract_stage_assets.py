# © 2026 crypthoda. All rights reserved.
"""Copy locally-owned map meshes and texture dictionaries near the selected point."""
import json,subprocess,struct,io,zipfile,math
from pathlib import Path
ROOT=Path(__file__).resolve().parent
GUEST=r'''
from pathlib import Path
import math,struct,sys,io,zipfile,json
cx,cy=map(float,sys.argv[1:3])
root=Path.home()/'.local/share/Steam/steamapps/common/Grand Theft Auto San Andreas'
models={}
for p in (root/'data/maps').rglob('*.ide'):
    for l in p.read_text(errors='replace').splitlines():
        a=[s.strip() for s in l.split(',')]
        if len(a)>=3 and a[0].isdigit():models[int(a[0])]=(a[1].lower(),a[2].lower())
with (root/'models/gta3.img').open('rb') as f:
    magic,n=struct.unpack('<4sI',f.read(8));assert magic==b'VER2';entries={}
    for _ in range(n):
        off,size,_,name=struct.unpack('<IHH24s',f.read(32));entries[name.split(b'\0')[0].decode('ascii','replace').lower()]=(off,size)
    near=[]
    for k,(off,size) in entries.items():
        if not k.endswith('.ipl'):continue
        f.seek(off*2048);b=f.read(size*2048)
        if b[:4]!=b'bnry' or len(b)<76:continue
        n=struct.unpack_from('<I',b,4)[0];start=struct.unpack_from('<I',b,28)[0]
        if n>100000 or start+n*40>len(b):continue
        for j in range(n):
            x,y,z,qx,qy,qz,qw,modelid,interior,lod=struct.unpack_from('<7f3i',b,start+j*40)
            model=models.get(modelid)
            if not model or (interior&255)!=0:continue
            d=math.hypot(x-cx,y-cy)
            if d>360:continue
            mesh,txd=model
            if mesh.startswith('lod') or mesh+'.dff' not in entries:continue
            near.append((d,mesh,txd,x,y,z,qx,qy,qz,qw))
    # Also include exterior text IPL placements, excluding distant LODs.
    for p in (root/'data/maps').rglob('*.ipl'):
        inst=False
        for line in p.read_text(errors='replace').splitlines():
            t=line.strip()
            if t.lower()=='inst':inst=True;continue
            if t.lower()=='end':inst=False;continue
            if not inst:continue
            v=[a.strip() for a in t.split(',')]
            if len(v)<11:continue
            try:
                model=models.get(int(v[0]));interior=int(v[2]);x,y,z,qx,qy,qz,qw=map(float,v[3:10]);d=math.hypot(x-cx,y-cy)
            except:continue
            if not model or (interior&255)!=0 or d>360:continue
            mesh,txd=model
            if mesh.startswith('lod') or mesh+'.dff' not in entries:continue
            near.append((d,mesh,txd,x,y,z,qx,qy,qz,qw))
    # Prioritize large terrain pieces around the region, then nearest placements.
    near.sort(key=lambda t:(0 if 'landbit' in t[1] or 'mountplat' in t[1] else 1,t[0]))
    picked=[];seen=set();files=set();total=0
    for d,mesh,txd,x,y,z,qx,qy,qz,qw in near:
        key=(mesh,round(x,3),round(y,3),round(z,3))
        if key in seen:continue
        if len(picked)>=110:break
        names=[mesh+'.dff',txd+'.txd'];new=[n for n in names if n in entries and n not in files]
        additional=sum(entries[n][1]*2048 for n in new)
        if total+additional>30*1024*1024:continue
        picked.append(dict(mesh=mesh,txd=txd,x=x,y=y,z=z,q=[qx,qy,qz,qw],distance=d));seen.add(key);files.update(new);total+=additional
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('placements.json',json.dumps({'center':[cx,cy],'placements':picked}))
        for name in sorted(files):
            off,size=entries[name];f.seek(off*2048);z.writestr(name,f.read(size*2048))
    sys.stdout.buffer.write(out.getvalue())
'''
def extract(x,y):
    if not (math.isfinite(x) and math.isfinite(y) and abs(x)<=3000 and abs(y)<=3000):raise ValueError("invalid point")
    ls=subprocess.check_output(['/usr/sbin/lsof','-nP','-iTCP:2222','-sTCP:LISTEN','-Fpn'],text=True);pid=next(s[1:] for s in ls.splitlines() if s.startswith('p'))
    proc=subprocess.check_output(['ps','-p',pid,'-o','comm='],text=True).strip()
    if proc!='/Applications/FX Steam Launcher.app/Contents/Resources/gvproxy' or '127.0.0.1:2222' not in ls:raise ValueError("FX is not listening locally")
    data=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','-o',f'UserKnownHostsFile={ROOT}/recordings/fx-hosts','-p','2222','steamos@127.0.0.1','python3','-',str(x),str(y)],input=GUEST.encode(),capture_output=True,check=True)
    loc=ROOT/'offline-assets'/f'{x:.3f}_{y:.3f}'
    loc.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(data.stdout)) as z:
        for i in z.infolist():
            if Path(i.filename).name!=i.filename or not i.filename.endswith((".dff",".txd",".json")):raise ValueError("Unexpected archive member")
            (loc/i.filename).write_bytes(z.read(i))
    print("Selected local assets",loc,len(list(loc.iterdir())),len(data.stdout))
    return loc
if __name__=="__main__":
    d=json.loads((ROOT/'location.json').read_text());extract(d['x'],d['y'])
