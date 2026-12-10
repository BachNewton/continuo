"""continuo as a desktop app: the instrument in its own window, no browser.

Starts the local server on a free port in a background thread, then opens a native
window (Edge WebView2 via pywebview) on it. Closing the window ends everything.

Kyle launches it with the Continuo shortcut in the repo root; see make_shortcut.ps1.
"""
import socket
import sys
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

import webview

sys.path.insert(0, str(Path(__file__).resolve().parent))
from serve import GUI, Handler  # noqa: E402


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main():
    port = free_port()
    server = ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=str(GUI)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    webview.create_window("continuo", f"http://127.0.0.1:{port}/", width=1180, height=780,
                          min_size=(900, 600), background_color="#121316")
    webview.start(private_mode=False)  # keep WebView2 storage, e.g. the MIDI permission
    server.shutdown()


if __name__ == "__main__":
    main()
