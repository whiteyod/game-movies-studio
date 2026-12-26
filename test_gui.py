# © 2026 crypthoda. All rights reserved.
import json, threading, unittest
from http.client import HTTPConnection
from http.server import HTTPServer
from pathlib import Path
from unittest.mock import patch
import gui

class GUI(unittest.TestCase):
    def setUp(self):
        self.src=(gui.ROOT/'example.txt').read_text()
    def test_example_compiles(self):
        self.assertEqual(len(gui.compile_text(self.src)),921)
    def test_invalid_inputs(self):
        for old,new in [('time 16 30','time 25 30'),('walk A -0.74 0','walk A 100 0'),('look B A 3800','look B B 3800'),('wait 400','wait 0'),('camera -1.84 -5.42 0.61 -1.84 0 0.01','camera 0 0 0 0 0 0')]:
            with self.subTest(new=new), self.assertRaises(ValueError):
                gui.compile_text(self.src.replace(old,new))
    def test_confirmation(self):
        with patch.object(gui.studio,'remote') as remote:
            for a in ('install','restore'):
                with self.assertRaises(ValueError): gui.run_action(a,{'scene':self.src})
            remote.assert_not_called()
    def test_invalid_install_no_write(self):
        with patch.object(gui.studio,'remote') as remote, patch.object(gui,'save_text') as save:
            with self.assertRaises(ValueError):
                gui.run_action('install',{'scene':'bad','confirmed':True})
            remote.assert_not_called(); save.assert_not_called()
    def test_http(self):
        srv=HTTPServer(('127.0.0.1',0),gui.Handler)
        t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
        c=HTTPConnection('127.0.0.1',srv.server_port,timeout=5)
        try:
            c.request('GET','/'); r=c.getresponse(); self.assertEqual(r.status,200); self.assertIn(b'Game Movies Studio',r.read())
            c.request('GET','/app.js'); r=c.getresponse(); self.assertEqual(r.status,200); r.read()
            c.request('GET','/api/scene'); r=c.getresponse(); self.assertEqual(r.status,200); data=json.loads(r.read())
            h={'Origin':f'http://127.0.0.1:{srv.server_port}','Content-Type':'application/json','X-Scene-Token':data['token']}
            c.request('POST','/api/validate',json.dumps({'scene':self.src}),h); r=c.getresponse(); self.assertEqual(r.status,200); r.read()
            c.request('POST','/api/validate',json.dumps({'scene':'bad'}),h); r=c.getresponse(); self.assertEqual(r.status,400); r.read()
            h['Origin']='http://evil.example'
            c.request('POST','/api/install',json.dumps({'scene':self.src,'confirmed':True}),h); r=c.getresponse(); self.assertEqual(r.status,403); r.read()
        finally:
            c.close();srv.shutdown();srv.server_close();t.join()

if __name__=='__main__': unittest.main()
