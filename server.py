import json
import os
import sqlite3
import time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

con = sqlite3.connect("locations.db", check_same_thread=False)
con.execute("CREATE TABLE IF NOT EXISTS hits (id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, data TEXT)")
con.commit()

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):
        p = urlparse(self.path).path
        if p == "/admin":
            rows = con.execute("SELECT ts, data FROM hits ORDER BY id DESC LIMIT 50").fetchall()
            items = "".join(
                f"<li><b>{time.strftime('%H:%M:%S', time.localtime(r[0]/1000))}</b> — <code>{r[1]}</code></li>"
                for r in rows) or "<li>هنوز کسی نیومده</li>"
            body = f"<html dir=rtl><head><meta charset=utf-8><title>موقعیت‌ها</title></head><body><h1>📍 موقعیت‌ها</h1><ul>{items}</ul></body></html>".encode()
            self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
            return
        try:
            with open("index.html","rb") as f: body = f.read()
        except FileNotFoundError:
            body = b"index.html not found"
        self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_POST(self):
        if urlparse(self.path).path != "/track":
            self.send_response(404); self.end_headers(); return
        n = int(self.headers.get("Content-Length", 0))
        data = self.rfile.read(n).decode()
        try:
            j = json.loads(data)
        except Exception:
            j = {"raw": data}
        con.execute("INSERT INTO hits (ts, data) VALUES (?,?)", (int(time.time()*1000), json.dumps(j, ensure_ascii=False)))
        con.commit()
        body = b'{"ok":true}'
        self.send_response(200); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    print(f"Listening on {port}")
    ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()