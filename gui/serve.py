"""Serve the browser instrument on localhost, and save its presets.

    .venv\\Scripts\\python gui\\serve.py [--port 8765]

then open http://localhost:8765. Standard library only.

    GET  /                    the instrument (files in gui/)
    GET  /presets             JSON list of preset names in presets/
    GET  /presets/<name>      one preset
    POST /presets/<name>      save a preset: {"chain": "bite", "params": {...}}
"""
import argparse
import json
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

GUI = Path(__file__).resolve().parent
PRESETS = GUI.parent / "presets"
CHAINS = ("bite", "deep grit")
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _-]{0,63}$")


def slug(name: str) -> str:
    return re.sub(r"\s+", "-", name.strip()).lower()


class Handler(SimpleHTTPRequestHandler):
    # Windows can map .js to text/plain in the registry, and module scripts then fail.
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                      ".js": "text/javascript", ".mjs": "text/javascript",
                      ".json": "application/json", ".css": "text/css", ".html": "text/html"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")  # edits show up on reload
        super().end_headers()

    def send_json(self, obj, status=200):
        body = json.dumps(obj, indent=1).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def preset_path(self):
        name = self.path.split("?")[0].removeprefix("/presets/")
        from urllib.parse import unquote
        name = unquote(name).removesuffix(".json")
        if not NAME.match(name):
            self.send_json({"error": "preset names: letters, digits, space, - and _"}, 400)
            return None
        return PRESETS / f"{slug(name)}.json"

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/presets", "/presets/"):
            names = sorted(p.stem for p in PRESETS.glob("*.json")) if PRESETS.exists() else []
            return self.send_json(names)
        if path.startswith("/presets/"):
            p = self.preset_path()
            if p is None:
                return
            if not p.exists():
                return self.send_json({"error": "no such preset"}, 404)
            return self.send_json(json.loads(p.read_text()))
        return super().do_GET()

    def do_POST(self):
        if not self.path.startswith("/presets/"):
            return self.send_json({"error": "not found"}, 404)
        p = self.preset_path()
        if p is None:
            return
        try:
            n = int(self.headers.get("Content-Length", 0))
            preset = json.loads(self.rfile.read(n))
            chain, params = preset["chain"], preset["params"]
            assert chain in CHAINS, f"chain must be one of {CHAINS}"
            assert isinstance(params, dict) and all(
                isinstance(k, str) and isinstance(v, (int, float)) and not isinstance(v, bool)
                for k, v in params.items()), "params: {name: number}"
        except (ValueError, KeyError, TypeError, AssertionError) as e:
            return self.send_json({"error": f"bad preset: {e}"}, 400)
        PRESETS.mkdir(exist_ok=True)
        p.write_text(json.dumps({"chain": chain, "params": params}, indent=2) + "\n")
        self.send_json({"saved": p.stem})

    def log_message(self, fmt, *args):
        if "/presets" in self.path or self.command == "POST":
            super().log_message(fmt, *args)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), partial(Handler, directory=str(GUI)))
    print(f"continuo instrument: http://localhost:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
