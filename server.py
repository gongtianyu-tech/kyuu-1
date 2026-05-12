#!/usr/bin/env python3
"""
本地静态站 + 轻量 API 代理（绕过 Tatoeba / Jisho 的浏览器跨域限制）。
用法: python3 server.py   或 PORT=8080 python3 server.py
"""
from __future__ import annotations

import json
import os
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
UA = "Mozilla/5.0 (compatible; ja-en-zh-translator/1.0; +https://github.com/)"


def _fetch_json(url: str, timeout: float = 25.0) -> tuple[int, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            status = resp.getcode() or 200
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, {"error": body[:500]}
    except urllib.error.URLError as e:
        return 502, {"error": str(e.reason)}

    try:
        return status, json.loads(raw.decode("utf-8"))
    except json.JSONDecodeError:
        return 502, {"error": "invalid JSON from upstream"}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, fmt: str, *args: Any) -> None:
        sys.stderr.write("%s - - [%s] %s\n" % (self.address_string(), self.log_date_time_string(), fmt % args))

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "private, max-age=60")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/health":
            self._send_json(200, {"ok": True, "service": "ja-zh-translator"})
            return

        if parsed.path == "/api/tatoeba":
            qs = urllib.parse.parse_qs(parsed.query)
            q = (qs.get("query") or [""])[0].strip()
            if not q:
                self._send_json(400, {"error": "missing query"})
                return
            page = max(1, min(50, int((qs.get("page") or ["1"])[0])))
            frm = (qs.get("from") or ["jpn"])[0].strip().lower()
            to = (qs.get("to") or ["cmn"])[0].strip().lower()
            allowed = {("jpn", "cmn"), ("cmn", "jpn")}
            if (frm, to) not in allowed:
                frm, to = "jpn", "cmn"
            enc = urllib.parse.quote(q, safe="")
            upstream = (
                f"https://tatoeba.org/en/api_v0/search?from={frm}&to={to}&query={enc}&page={page}"
            )
            status, data = _fetch_json(upstream)
            self._send_json(status if status != 200 else 200, data)
            return

        if parsed.path == "/api/jisho":
            qs = urllib.parse.parse_qs(parsed.query)
            kw = (qs.get("keyword") or [""])[0].strip()
            if not kw:
                self._send_json(400, {"error": "missing keyword"})
                return
            enc = urllib.parse.quote(kw, safe="")
            upstream = f"https://jisho.org/api/v1/search/words?keyword={enc}"
            status, data = _fetch_json(upstream)
            self._send_json(status if status != 200 else 200, data)
            return

        super().do_GET()


def _pick_bind_port() -> list[int]:
    raw = os.environ.get("PORT", "5173").strip()
    if raw in ("", "0"):
        return [0]
    p0 = int(raw)
    return [p0] + list(range(p0 + 1, p0 + 40)) + [0]


def _browse_url(listen_addr: str, listen_port: int) -> str:
    """本机打开浏览器时使用的主机名（0.0.0.0 时改为 127.0.0.1）。"""
    if listen_addr in ("0.0.0.0", "::"):
        return f"http://127.0.0.1:{listen_port}/"
    if ":" in listen_addr and not listen_addr.startswith("["):
        return f"http://[{listen_addr}]:{listen_port}/"
    return f"http://{listen_addr}:{listen_port}/"


def _maybe_open_browser(url: str) -> None:
    if os.environ.get("NO_BROWSER") == "1":
        return

    def _open() -> None:
        try:
            webbrowser.open(url)
        except Exception:
            pass

    threading.Timer(0.4, _open).start()


def main() -> None:
    os.chdir(ROOT)
    addr = (os.environ.get("HOST", "127.0.0.1") or "127.0.0.1").strip()
    candidates = _pick_bind_port()

    ThreadingHTTPServer.allow_reuse_address = True
    httpd: ThreadingHTTPServer | None = None
    last_err: OSError | None = None
    for p in candidates:
        try:
            httpd = ThreadingHTTPServer((addr, p), Handler)
            break
        except OSError as e:
            last_err = e
            continue
    if httpd is None:
        sys.stderr.write("无法绑定任何端口（已尝试首选端口及递增备用端口）。\n")
        if last_err:
            sys.stderr.write(f"最后一次错误: {last_err}\n")
        sys.stderr.write("可尝试: PORT=0 python3 server.py  （由系统分配空闲端口）\n")
        sys.stderr.write("局域网: HOST=0.0.0.0 PORT=0 python3 server.py\n")
        raise SystemExit(1)

    _host, actual_port = httpd.server_address[:2]
    url = _browse_url(addr, int(actual_port))
    health = url.rstrip("/") + "/api/health"

    print("")
    print("=" * 62)
    print("  本地站点已启动（请用下面地址访问，不要再用 file:// 打开 HTML）")
    print("")
    print("   ", url)
    print("")
    print("   健康检查:", health)
    print("=" * 62)
    print(f"工作目录: {ROOT}")
    print("按 Ctrl+C 停止。若未自动弹出浏览器，请手动复制上面的地址。")
    print("不想自动打开浏览器: NO_BROWSER=1 python3 server.py")
    print("")

    _maybe_open_browser(url)

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")


if __name__ == "__main__":
    main()
