# © 2026 crypthoda. All rights reserved.
from pathlib import Path
import hashlib, os, sys, base64, tempfile, fcntl
stock='c06162725bbc5429f7a871a29633ae5faa5b1f6a23ddbaa42c8d2fed70021b3e'
def sha(data): return hashlib.sha256(data).hexdigest()
def save(p,data,mode):
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as t:
        t.write(data)
        t.flush()
        os.fsync(t.fileno())
        os.chmod(t.name,mode)
    os.replace(t.name,p)
    if p.read_bytes()!=data: raise RuntimeError('Write verification failed')
def run(home,action,payload=''):
    p=home/'.local/share/Steam/steamapps/common/Grand Theft Auto San Andreas/data/script/main.scm'
    folder=home/'kola-duet'
    original=folder/'stock.scm'
    marker=folder/'studio.sha256'
    if not original.is_file() or sha(original.read_bytes())!=stock:
        raise ValueError('Backup missing or different. No changes.')
    with original.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        current=sha(p.read_bytes())
        if current!=stock and (not marker.exists() or current!=marker.read_text()):
            raise ValueError('Unknown main.scm. No changes.')
        if action=='status': return 'Original GTA' if current==stock else 'Scene installed'
        data=original.read_bytes()
        if action=='install':
            if current!=stock: raise ValueError('Restore first with 5')
            code=base64.b64decode(payload,validate=True)
            if not 100<=len(code)<=8192: raise ValueError('Unexpected scene size')
            data=data[:55976]+code+data[55976+len(code):]
            save(marker,sha(data).encode(),0o600)
        elif action!='restore': raise ValueError('Unknown command')
        if current!=sha(data): save(p,data,original.stat().st_mode & 0o777)
        return 'Scene installed' if action=='install' else 'Original GTA verified'
if __name__=='__main__': print(run(Path.home(),*sys.argv[1:]))
