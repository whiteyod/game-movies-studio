# © 2026 crypthoda. All rights reserved.
"""Local GUI for the existing standalone GTA scene compiler."""
import contextlib, io, json, os, secrets, subprocess, tempfile, threading, webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse
import studio
from build import build
from worldmap import world_to_pixel

ROOT = Path(__file__).resolve().parent
SCENE = ROOT / "scene.txt"
LOCATION = ROOT / "location.json"
TOKEN = secrets.token_urlsafe(32)
ACTIONS = {"validate", "save", "status", "install", "restore", "record", "location"}
MAX_BODY = 128 * 1024

def compile_text(source):
    if not isinstance(source, str) or not source.strip() or len(source.encode()) > MAX_BODY:
        raise ValueError("Сценарий пустой или слишком большой.")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "scene.txt"
        p.write_text(source)
        return build(p)

def save_text(source):
    compile_text(source)
    with tempfile.NamedTemporaryFile(mode="w", dir=ROOT, delete=False) as f:
        f.write(source)
        f.flush()
        os.fsync(f.fileno())
        path = Path(f.name)
    try:
        os.replace(path, SCENE)
    finally:
        path.unlink(missing_ok=True)

def run_action(action, data):
    if action not in ACTIONS:
        raise ValueError("Неизвестная команда.")
    if action == "location":
        x,y=data.get("x"),data.get("y")
        if type(x) not in (int,float) or type(y) not in (int,float):
            raise ValueError("Нужны числовые координаты X/Y.")
        world_to_pixel(x,y)
        result={"x":round(x,3),"y":round(y,3),"z":None,"verified":False}
        if (result["x"],result["y"])==(2495,-1681.5):result.update(z=13.5,verified=True,xy_verified=True)
        elif (result["x"],result["y"])==(-2310,-1621.974):result.update(xy_verified=True)
        with tempfile.NamedTemporaryFile(mode="w",dir=ROOT,delete=False) as t:
            json.dump(result,t,ensure_ascii=False,indent=2); tmp=Path(t.name)
        try: os.replace(tmp,LOCATION)
        finally: tmp.unlink(missing_ok=True)
        try:
            from offline_stage import preview_for
            meta=preview_for(result["x"],result["y"])
            return f'Точка сохранена. Автономная подложка готова: {meta["coverage"]:.0%} покрытия. Высоту коллизии ещё нужно проверить в GTA.'
        except Exception as exc:
            return f"Точка сохранена. Детальная подложка пока недоступна ({type(exc).__name__}); будет показан радар."
    if action in ("validate", "save", "install"):
        source = data.get("scene")
        code = compile_text(source)
        if action == "validate":
            return f"Сценарий собран: {len(code)} байт."
        if action == "save":
            save_text(source)
            return "Сцена сохранена в копии проекта."
        if data.get("confirmed") is not True:
            raise ValueError("Подтверди, что GTA полностью закрыта.")
        if LOCATION.is_file():
            selected=json.loads(LOCATION.read_text())
            if (selected.get("x"),selected.get("y"))!=(2495,-1681.5):
                raise ValueError("Выбрана новая площадка. Пока доступна разведка; перенос полной сцены ещё не реализован. Верни текущую площадку в разделе Локация и сохрани точку, если хочешь установить старую сцену.")
        save_text(source)
    if action == "restore" and data.get("confirmed") is not True:
        raise ValueError("Подтверди, что GTA полностью закрыта.")
    with contextlib.redirect_stdout(io.StringIO()) as output:
        if action == "record":
            studio.record()
        else:
            studio.remote(action)
    return output.getvalue().strip() or "Готово."

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_): pass
    def send_data(self, code, payload, kind="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)
    def reply(self, code, obj):
        self.send_data(code, json.dumps(obj, ensure_ascii=False).encode())
    def valid_host(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"
    def do_GET(self):
        if not self.valid_host():
            return self.reply(403, {"error":"Forbidden"})
        path = urlparse(self.path).path
        if path == "/":
            return self.send_data(200, (ROOT/"index.html").read_bytes(), "text/html; charset=utf-8")
        if path == "/app.js":
            return self.send_data(200, (ROOT/"app.js").read_bytes(), "text/javascript; charset=utf-8")
        if path in ("/api/offline-stage","/offline-stage.png"):
            try:
                from urllib.parse import parse_qs
                from offline_stage import cached_preview,cache_path
                q=parse_qs(urlparse(self.path).query);x=float(q["x"][0]);y=float(q["y"][0])
                meta=cached_preview(x,y)
                if meta is None:return self.reply(404, {"error":"No preview"})
                if path=="/api/offline-stage":return self.reply(200,meta)
                return self.send_data(200,(cache_path(x,y)/"preview.png").read_bytes(),"image/png")
            except (ValueError,KeyError,OSError,ImportError):return self.reply(404,{"error":"Preview unavailable"})
        if path == "/world-map.png" and (ROOT/"world-map.png").is_file():
            return self.send_data(200, (ROOT/"world-map.png").read_bytes(), "image/png")
        if path == "/worldmap.js":
            return self.send_data(200, (ROOT/"worldmap.js").read_bytes(), "text/javascript; charset=utf-8")
        if path == "/stage-scout.jpg" and (ROOT/"stage-scout.jpg").is_file():
            return self.send_data(200, (ROOT/"stage-scout.jpg").read_bytes(), "image/jpeg")
        if path == "/stage.jpg" and (ROOT/"stage.jpg").is_file():
            return self.send_data(200, (ROOT/"stage.jpg").read_bytes(), "image/jpeg")
        if path == "/api/scene":
            return self.reply(200, {"scene": SCENE.read_text(), "example": (ROOT/"example.txt").read_text(), "token":TOKEN,"location":json.loads(LOCATION.read_text()) if LOCATION.is_file() else {"x":2495,"y":-1681.5,"z":13.5,"verified":True}})
        self.reply(404, {"error":"Not found"})
    def do_POST(self):
        if not self.valid_host() or self.headers.get("Origin") != f"http://127.0.0.1:{self.server.server_port}" or self.headers.get("X-Scene-Token") != TOKEN:
            return self.reply(403, {"error":"Forbidden"})
        try:
            if self.headers.get_content_type() != "application/json":
                raise ValueError("Неверный формат.")
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= MAX_BODY:
                raise ValueError("Неверный размер запроса.")
            data = json.loads(self.rfile.read(n))
            if not isinstance(data, dict):
                raise ValueError("Неверный формат.")
            action = self.path.removeprefix("/api/")
            self.reply(200, {"message":run_action(action, data)})
        except subprocess.CalledProcessError as e:
            stderr = e.stderr.decode(errors="replace") if isinstance(e.stderr, bytes) else str(e.stderr or "")
            self.reply(400, {"error":stderr.strip().splitlines()[-1] if stderr.strip() else "Команда FX не выполнена. Проверь FX/SSH и состояние GTA."})
        except (ValueError, TypeError, KeyError, IndexError, OSError) as e:
            self.reply(400, {"error":str(e)})
        except Exception:
            self.reply(500, {"error":"Ошибка операции. Проверь состояние GTA перед повтором."})

if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", int(os.environ.get("GTA_STUDIO_PORT", "0"))), Handler) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Game Movies Studio — {url}\nОставь окно Терминала открытым; Ctrl+C завершает панель.")
        threading.Timer(.2, lambda: webbrowser.open(url)).start()
        try: server.serve_forever()
        except KeyboardInterrupt: pass
