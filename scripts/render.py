#!/usr/bin/env python3
"""ffmpeg-motion deterministic renderer: single-instance Headless Chrome via CDP -> FFmpeg MP4.
Zero third-party Python dependencies. Launches Chrome ONCE for the entire video (no crash dialogs, ~10x faster).
"""
from __future__ import annotations

import argparse
import base64
import functools
import http.server
import json
import os
import shutil
import socket
import struct
import subprocess
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

BROWSER_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    shutil.which("google-chrome") or "",
    shutil.which("chromium") or "",
    shutil.which("chromium-browser") or "",
    shutil.which("msedge") or "",
]


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass


def start_local_server(root: Path) -> tuple[http.server.ThreadingHTTPServer, int]:
    handler = functools.partial(_QuietHandler, directory=str(root))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def find_browser(explicit: str | None) -> str:
    if explicit and Path(explicit).exists():
        return explicit
    for cand in BROWSER_CANDIDATES:
        if cand and Path(cand).exists():
            return cand
    raise SystemExit("Error: No Chrome/Edge/Chromium binary found. Pass --browser /path/to/chrome.")


class MinimalWS:
    """Tiny RFC6455 client for local Chrome DevTools Protocol (no pip packages needed)."""

    def __init__(self, ws_url: str) -> None:
        assert ws_url.startswith("ws://")
        rest = ws_url[5:]
        host_port, path = rest.split("/", 1)
        path = "/" + path
        host, port_s = host_port.split(":")
        self.sock = socket.create_connection((host, int(port_s)), timeout=30)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host_port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("WebSocket handshake failed")
            buf += chunk
        self._extra = buf.split(b"\r\n\r\n", 1)[1]
        self._id = 0

    def _recv_exact(self, n: int) -> bytes:
        while len(self._extra) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise RuntimeError("WebSocket closed unexpectedly")
            self._extra += chunk
        out, self._extra = self._extra[:n], self._extra[n:]
        return out

    def send_text(self, text: str) -> None:
        payload = text.encode("utf-8")
        mask = os.urandom(4)
        header = bytearray([0x81])
        length = len(payload)
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", length))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", length))
        header.extend(mask)
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def recv_message(self) -> str:
        chunks: list[bytes] = []
        while True:
            b1, b2 = self._recv_exact(2)
            fin = (b1 & 0x80) != 0
            opcode = b1 & 0x0F
            masked = (b2 & 0x80) != 0
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._recv_exact(8))[0]
            mask = self._recv_exact(4) if masked else b""
            data = self._recv_exact(length)
            if masked:
                data = bytes(b ^ mask[i & 3] for i, b in enumerate(data))
            if opcode == 0x8:
                raise RuntimeError("WebSocket closed by browser")
            if opcode == 0x9:  # ping -> pong
                continue
            chunks.append(data)
            if fin:
                return b"".join(chunks).decode("utf-8")

    def call(self, method: str, params: dict | None = None) -> dict:
        self._id += 1
        req_id = self._id
        self.send_text(json.dumps({"id": req_id, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self.recv_message())
            if msg.get("id") == req_id:
                if "error" in msg:
                    raise RuntimeError(f"CDP {method} error: {msg['error']}")
                return msg.get("result", {})

    def close(self) -> None:
        try:
            self.sock.close()
        except Exception:
            pass


def wait_for_page_ws(cdp_port: int) -> str:
    url = f"http://127.0.0.1:{cdp_port}/json"
    for _ in range(80):
        try:
            with urllib.request.urlopen(url, timeout=1) as r:
                targets = json.loads(r.read().decode())
                for t in targets:
                    if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                        return t["webSocketDebuggerUrl"]
        except Exception:
            time.sleep(0.1)
    raise RuntimeError("Timed out waiting for Chrome DevTools target")


def main() -> None:
    p = argparse.ArgumentParser(description="Render deterministic HTML animation to MP4 via CDP + FFmpeg.")
    p.add_argument("entry", help="Path to index.html or http(s):// URL")
    p.add_argument("--width", type=int, default=1920, help="Video width (default: 1920)")
    p.add_argument("--height", type=int, default=1080, help="Video height (default: 1080)")
    p.add_argument("--fps", type=int, default=60, help="Frames per second (default: 60)")
    p.add_argument("--duration", type=float, required=True, help="Duration in seconds")
    p.add_argument("--output", "-o", type=Path, default=Path("out.mp4"), help="Output MP4 path")
    p.add_argument("--crf", type=int, default=18, help="H.264 CRF quality (default: 18)")
    p.add_argument("--browser", help="Explicit path to Chrome/Edge executable")
    args = p.parse_args()

    if not shutil.which("ffmpeg"):
        raise SystemExit("Error: ffmpeg not found in PATH.")

    browser = find_browser(args.browser)
    srv = None
    if args.entry.startswith(("http://", "https://")):
        url = args.entry
    else:
        entry_path = Path(args.entry).resolve()
        srv, http_port = start_local_server(entry_path.parent)
        url = f"http://127.0.0.1:{http_port}/{entry_path.name}?t=0"

    total_frames = max(1, int(round(args.duration * args.fps)))
    cdp_port = find_free_port()
    args.output.parent.mkdir(parents=True, exist_ok=True)

    print(f"[ffmpeg-motion] Rendering {total_frames} frames ({args.width}x{args.height} @ {args.fps}fps) via single-instance CDP...")
    with tempfile.TemporaryDirectory(prefix="ffmpeg-motion-profile-") as profile_dir:
        chrome = subprocess.Popen(
            [
                browser,
                "--headless=new",
                "--no-first-run",
                "--no-default-browser-check",
                "--hide-scrollbars",
                "--disable-background-timer-throttling",
                "--disable-renderer-backgrounding",
                f"--user-data-dir={profile_dir}",
                f"--remote-debugging-port={cdp_port}",
                f"--window-size={args.width},{args.height}",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        ws: MinimalWS | None = None
        ff: subprocess.Popen | None = None
        try:
            ws_url = wait_for_page_ws(cdp_port)
            ws = MinimalWS(ws_url)
            ws.call("Page.enable")
            ws.call(
                "Emulation.setDeviceMetricsOverride",
                {"width": args.width, "height": args.height, "deviceScaleFactor": 1, "mobile": False},
            )
            ws.call("Page.navigate", {"url": url})

            # Wait until page loads and window.__seekTo is ready
            for _ in range(100):
                res = ws.call(
                    "Runtime.evaluate",
                    {"expression": "document.readyState === 'complete' && typeof window.__seekTo === 'function'", "returnByValue": True},
                )
                if res.get("result", {}).get("value") is True:
                    break
                time.sleep(0.05)

            # Give fetch('./data.json') a brief moment to build DOM
            time.sleep(0.25)

            # Stream PNG frames directly into FFmpeg stdin (zero temp PNG disk bloat!)
            ff = subprocess.Popen(
                [
                    "ffmpeg",
                    "-y",
                    "-loglevel",
                    "error",
                    "-f",
                    "image2pipe",
                    "-vcodec",
                    "png",
                    "-framerate",
                    str(args.fps),
                    "-i",
                    "-",
                    "-c:v",
                    "libx264",
                    "-crf",
                    str(args.crf),
                    "-pix_fmt",
                    "yuv420p",
                    "-movflags",
                    "+faststart",
                    str(args.output),
                ],
                stdin=subprocess.PIPE,
            )
            assert ff.stdin is not None

            step = max(1, total_frames // 10)
            for i in range(total_frames):
                t = i / args.fps
                ws.call(
                    "Runtime.evaluate",
                    {
                        "expression": f"new Promise(r => {{ window.__seekTo({t:.6f}); requestAnimationFrame(() => r(true)); }})",
                        "awaitPromise": True,
                    },
                )
                shot = ws.call("Page.captureScreenshot", {"format": "png"})
                ff.stdin.write(base64.b64decode(shot["data"]))
                if (i + 1) % step == 0 or (i + 1) == total_frames:
                    print(f"  frames: {i + 1}/{total_frames}", flush=True)

            ff.stdin.close()
            ff.wait()
            if ff.returncode != 0:
                raise RuntimeError(f"ffmpeg exited with code {ff.returncode}")
            print(f"[ffmpeg-motion] Done: {args.output.resolve()}")
        finally:
            if ws is not None:
                ws.close()
            chrome.terminate()
            try:
                chrome.wait(timeout=5)
            except subprocess.TimeoutExpired:
                chrome.kill()
            if srv is not None:
                srv.shutdown()


if __name__ == "__main__":
    main()
