#!/usr/bin/env python3
"""Local server for the game: python3 serve.py [port]"""
import http.server, os, sys
class S(http.server.ThreadingHTTPServer):
    request_queue_size = 128
class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".mjs": "text/javascript", ".webp": "image/webp", ".bin": "application/octet-stream"}
    def end_headers(self): self.send_header("Cache-Control", "no-cache"); super().end_headers()
    def log_message(self, *a): pass
os.chdir(os.path.dirname(os.path.abspath(__file__)))
port = int(sys.argv[1]) if len(sys.argv) > 1 else 8791
print(f"DolomitesGP: http://localhost:{port}", flush=True)
S(("127.0.0.1", port), H).serve_forever()
