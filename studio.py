# © 2026 crypthoda. All rights reserved.
import base64,subprocess,shlex,datetime,os,json,time
from pathlib import Path
from build import build
root=Path(__file__).resolve().parent
os.chdir(root)
out=root/'recordings'
scene=root/'scene.txt'
if not scene.exists(): scene.write_bytes((root/'example.txt').read_bytes())
out.mkdir(exist_ok=True)
def remote(action, compiled=None):
    if compiled is not None and (action!='install' or not isinstance(compiled,bytes) or not 100<=len(compiled)<=8192):
        raise ValueError('Unexpected probe payload')
    code=base64.b64encode(compiled if compiled is not None else build(scene)).decode() if action=='install' else ''
    listeners=subprocess.check_output(['/usr/sbin/lsof','-nP','-iTCP:2222','-sTCP:LISTEN','-Fpn'],text=True)
    pid=next(s[1:] for s in listeners.splitlines() if s.startswith('p'))
    proc=subprocess.check_output(['ps','-p',pid,'-o','comm='],text=True).strip()
    if proc!='/Applications/FX Steam Launcher.app/Contents/Resources/gvproxy' or '127.0.0.1:2222' not in listeners:
        raise ValueError('FX Steam Launcher is not listening on localhost')
    args=['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=accept-new','-o','ConnectTimeout=5',
          '-o',f'UserKnownHostsFile={out}/fx-hosts','-p','2222','steamos@127.0.0.1',
          shlex.join(['python3','-',action,code])]
    result=subprocess.run(args,input=(root/'guest.py').read_bytes(),check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    print(result.stdout.decode(errors='replace').strip())
def record():
    target=out/('scene-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
    print('Запись окна FX начнётся через 4 секунды. Переключись в GTA и держи окно активным.')
    time.sleep(4)
    subprocess.run([out/'record',target.with_suffix('.mov'),'36'],check=True,stdout=subprocess.DEVNULL)
    subprocess.run(['ffmpeg','-n','-loglevel','error','-i',target.with_suffix('.mov'),'-an','-vf',
        'crop=trunc(min(iw\\,ih*4/3)/2)*2:ih,fps=25','-c:v','libx264','-crf','16','-movflags','+faststart',target.with_suffix('.mp4')],check=True)
    probe=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames,duration','-of','json',target.with_suffix('.mov')],text=True)
    try:
        stream=json.loads(probe)['streams'][0]
        actual=int(stream['nb_frames'])/float(stream['duration'])
        print(f'Реальный FPS захвата: {actual:.1f}.')
        if actual<20: print('ВНИМАНИЕ: мало исходных кадров. Повтори запись с GTA на переднем плане.')
    except (ValueError, KeyError, IndexError, ZeroDivisionError):
        print('Не удалось измерить фактический FPS захвата.')
    print(target.with_suffix('.mp4'))
    subprocess.run(['open','-R',target.with_suffix('.mp4')])
if __name__=='__main__':
    while True:
        try:
            print('\n1 Открыть сцену   2 Проверить текст   3 Установить сцену\n4 Записать видео  5 Вернуть оригинал  6 Статус GTA   0 Выход')
            k=input('> ').strip()
            if k=='0': break
            if k=='1': subprocess.run(['open','-e',scene])
            if k=='2': print('Сценарий собран, байт',len(build(scene)))
            if k=='3':
                remote('install')
                print('В FX выбери Play → Start Game → New Game. Сохранения не загружай. После съёмки закрой GTA и нажми 5.')
            if k=='4': record()
            if k=='5': remote('restore')
            if k=='6': remote('status')
        except EOFError: break
        except (Exception,KeyboardInterrupt) as e:
            print('Ошибка.',e if isinstance(e, ValueError) else type(e).__name__,'\nПроверь FX и SSH. Если сцена установлена, закрой GTA и выбери 5.')
