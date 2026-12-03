"""Small HTTP adapter for the Slicer annotation queue."""
from __future__ import annotations

import hmac
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable

from annotation_protocol import parse_batch_payload, success_payload


class AnnotationListener:
    def __init__(self, on_batch: Callable[[str, list[dict]], None], host='127.0.0.1', port=5555):
        self.on_batch = on_batch
        self.host = host
        self.port = port
        self.server = None
        self.thread = None

    def start(self):
        listener = self

        class Handler(BaseHTTPRequestHandler):
            def _cors(self):
                self.send_header('Access-Control-Allow-Origin', '*')
                self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
                self.send_header('Access-Control-Allow-Headers', 'Content-Type, X-EchoLink-Desktop-Key')

            def do_OPTIONS(self):
                self.send_response(204)
                self._cors()
                self.end_headers()

            def do_POST(self):
                if self.path != '/api/annotation/batch':
                    self.send_error(404)
                    return
                expected = os.environ.get('DESKTOP_UPLOAD_TOKEN', '')
                received = self.headers.get('X-EchoLink-Desktop-Key', '')
                if expected and not hmac.compare_digest(expected.encode(), received.encode()):
                    self.send_error(403)
                    return
                try:
                    length = int(self.headers.get('Content-Length', '0'))
                    if not 0 < length <= 100_000:
                        self.send_error(413)
                        return
                    payload = json.loads(self.rfile.read(length).decode('utf-8'))
                    dataset_id, items = parse_batch_payload(payload)
                    listener.on_batch(dataset_id, items)
                    body = json.dumps(success_payload(len(items)), ensure_ascii=False).encode('utf-8')
                    self.send_response(202)
                    self._cors()
                    self.send_header('Content-Type', 'application/json; charset=utf-8')
                    self.send_header('Content-Length', str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except (ValueError, json.JSONDecodeError) as exc:
                    body = json.dumps({'success': False, 'message': str(exc)}, ensure_ascii=False).encode('utf-8')
                    self.send_response(400)
                    self._cors()
                    self.send_header('Content-Type', 'application/json; charset=utf-8')
                    self.send_header('Content-Length', str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except Exception as exc:
                    body = json.dumps({'success': False, 'message': str(exc)}, ensure_ascii=False).encode('utf-8')
                    self.send_response(500)
                    self._cors()
                    self.send_header('Content-Type', 'application/json; charset=utf-8')
                    self.send_header('Content-Length', str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)

            def log_message(self, format, *args):
                return

        self.server = ThreadingHTTPServer((self.host, self.port), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, name='EchoLinkAnnotationHTTP', daemon=True)
        self.thread.start()
        return self

    def stop(self):
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()
            self.server = None
        if self.thread is not None:
            self.thread.join(timeout=2)
            self.thread = None
