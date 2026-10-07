"""
모의 공공 웹사이트 서버 (쿼리 값에 따라 다른 게시글을 보여주기 위해 정적 서버 대신 사용)

단독 실행:  python tests/mock_server.py   → http://127.0.0.1:8765/
"""
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

SITE = Path(__file__).parent / "mock_site"

ROUTES = {
    ("", None): "index.html",
    ("/board/list", None): "list.html",
    ("/board/view", "1024"): "view_1024.html",
    ("/board/view", "1180"): "view_1180.html",
    ("/widget/notice", None): "widget_notice.html",
    ("/widget/inner", None): "widget_inner.html",
}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        u = urlparse(self.path)
        path = u.path.rstrip("/")
        qid = parse_qs(u.query).get("id", [None])[0]
        if path == "/files/manual.pdf":
            body = b"%PDF-1.4 mock"
            self.send_response(200)
            self.send_header("Content-Type", "application/pdf")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        name = ROUTES.get((path, qid))
        if not name:
            self.send_response(404)
            self.end_headers()
            return
        body = (SITE / name).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def start_server(port: int = 0):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


if __name__ == "__main__":
    srv, base = start_server(8765)
    print(f"모의 사이트 실행 중: {base}/  (Ctrl+C 로 종료)")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        srv.shutdown()
