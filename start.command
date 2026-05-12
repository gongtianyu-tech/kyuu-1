#!/bin/bash
# 双击本文件：在本目录启动本地网页服务（server.py 成功绑定后会尝试自动打开浏览器）
set -e
cd "$(dirname "$0")"

PY=""
if [[ -x "/usr/bin/python3" ]]; then
  PY="/usr/bin/python3"
elif command -v python3 >/dev/null 2>&1; then
  PY="python3"
fi

if [[ -z "$PY" ]]; then
  osascript -e 'display alert "未找到 Python" message "请先安装 Python 3（macOS 通常自带 /usr/bin/python3）。" buttons {"好"}' 2>/dev/null || true
  echo "错误：未找到 python3"
  read -r _
  exit 1
fi

export HOST="${HOST:-127.0.0.1}"
# 未设置 PORT 时交给 server.py：默认从 5173 起尝试多个端口，避免「端口被占用」导致启动失败
if [[ -n "${PORT:-}" ]]; then
  export PORT
fi

echo "工作目录: $(pwd)"
echo "正在启动 server.py（前台运行，关闭本窗口即停止服务）…"
echo "手机/局域网访问本机：可先 export HOST=0.0.0.0 PORT=0 再运行本脚本。"
echo ""

exec "$PY" server.py
