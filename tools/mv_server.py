"""Receive canvas captures from a local 3D page and save them as files.

Run:   python3 capture_server.py <out_dir> [port=8767]
Page:  fetch('http://127.0.0.1:8767/save?name=kitchen_3d.jpg',
             {method:'POST', body: canvas.toDataURL('image/jpeg', .92)})
The page's renderer needs preserveDrawingBuffer: true, and the capture must run right after a render.
Only plain file names are accepted; files are written inside <out_dir> only.
"""
import base64, os, re, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8767
os.makedirs(OUT, exist_ok=True)

class H(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')

    def do_OPTIONS(self):
        self.send_response(204); self._cors(); self.end_headers()

    def do_POST(self):
        name = parse_qs(urlparse(self.path).query).get('name', [''])[0]
        if not re.fullmatch(r'[A-Za-z0-9_\-]+\.(jpg|jpeg|png|webp|json|glb)', name):
            self.send_response(400); self._cors(); self.end_headers(); return
        body = self.rfile.read(int(self.headers.get('Content-Length', 0))).decode()
        data = body.encode() if name.endswith('.json') else base64.b64decode(body.split(',', 1)[1] if ',' in body else body)
        with open(os.path.join(OUT, name), 'wb') as f:
            f.write(data)
        self.send_response(200); self._cors(); self.end_headers(); self.wfile.write(b'ok')
        print('saved', name, len(data), flush=True)

    def log_message(self, *a):
        pass

HTTPServer(('127.0.0.1', PORT), H).serve_forever()
