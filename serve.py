#!/usr/bin/env python3
"""Serve the page and refresh its news data every ten minutes."""

from __future__ import annotations

import argparse
import subprocess
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
REFRESH_SCRIPT = BASE_DIR / "refresh_news.py"


def refresh() -> None:
    try:
        subprocess.run(
            [sys.executable, str(REFRESH_SCRIPT), "--hours", "72"],
            cwd=BASE_DIR,
            check=True,
        )
    except Exception as error:
        print(f"News refresh failed; keeping the previous edition: {error}", flush=True)


def schedule_refresh(stop: threading.Event) -> None:
    while not stop.wait(600):
        refresh()


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()

    refresh()
    stop = threading.Event()
    worker = threading.Thread(target=schedule_refresh, args=(stop,), daemon=True)
    worker.start()

    handler = lambda *handler_args, **handler_kwargs: Handler(
        *handler_args, directory=str(BASE_DIR), **handler_kwargs
    )
    server = ThreadingHTTPServer(("0.0.0.0", args.port), handler)
    print(f"本周见已启动：http://localhost:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        server.server_close()


if __name__ == "__main__":
    main()
