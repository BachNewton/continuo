"""The vocabulary board as a desktop app: a grid of pre-rendered clips, one quality per
row, so "grit +1, air -1" means the same thing to Kyle and Claude.

Starts a tiny local server on a free port in a background thread, then opens a native
window (Edge WebView2 via pywebview) on it. Closing the window ends everything.
Kyle launches it with Board.lnk in the repo root; see make_shortcut.ps1. The clips
come from board/build.py.

    GET  /                  the board (files in board/)
    GET  /clips/<base>/...  rendered clips from renders/board/
    GET  /notes/<base>      Kyle's note for that base (board/notes/<base>.md)
    POST /notes/<base>      save it (plain text body)
"""
import re
import socket
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

BOARD = Path(__file__).resolve().parent
CLIPS = BOARD.parent / "renders" / "board"
NOTES = BOARD / "notes"
NAME = re.compile(r"^[a-z0-9-]{1,32}$")


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                      ".js": "text/javascript", ".json": "application/json",
                      ".css": "text/css", ".html": "text/html", ".wav": "audio/wav"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")  # a rebuild shows up on reload
        super().end_headers()

    def translate_path(self, path):
        p = path.split("?")[0]
        if p.startswith("/clips/"):
            rel = Path(unquote(p.removeprefix("/clips/")))
            target = (CLIPS / rel).resolve()
            if CLIPS.resolve() in target.parents:
                return str(target)
            return str(CLIPS / "missing")
        return super().translate_path(path)

    def send_text(self, text, status=200):
        body = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def note_path(self):
        name = self.path.split("?")[0].removeprefix("/notes/")
        return NOTES / f"{name}.md" if NAME.match(name) else None

    def do_GET(self):
        if self.path.startswith("/notes/"):
            p = self.note_path()
            if p is None:
                return self.send_text("bad name", 400)
            return self.send_text(p.read_text(encoding="utf-8") if p.exists() else "")
        return super().do_GET()

    def do_POST(self):
        p = self.note_path() if self.path.startswith("/notes/") else None
        if p is None:
            return self.send_text("not found", 404)
        n = int(self.headers.get("Content-Length", 0))
        text = self.rfile.read(min(n, 1 << 20)).decode("utf-8", "replace")
        NOTES.mkdir(exist_ok=True)
        if text.strip():
            p.write_text(text.rstrip() + "\n", encoding="utf-8")
        elif p.exists():
            p.unlink()
        self.send_text("saved")

    def log_message(self, fmt, *args):
        if self.command == "POST" or "--log" in sys.argv:
            super().log_message(fmt, *args)


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def serve(port: int) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=str(BOARD)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main():
    port = free_port()
    server = serve(port)
    if "--serve" in sys.argv:  # no window: for checking the server alone
        print(f"board: http://127.0.0.1:{port}/", flush=True)
        threading.Event().wait()
    import webview
    webview.create_window("vocabulary board", f"http://127.0.0.1:{port}/", width=820,
                          height=900, min_size=(660, 820), background_color="#121316")
    webview.start()
    server.shutdown()


if __name__ == "__main__":
    main()
