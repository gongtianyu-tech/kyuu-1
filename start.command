#!/bin/bash
# 双击本文件：在本目录启动本地网页服务并打开浏览器（解决 file:// 无法翻译的问题）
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

PORT="${PORT:-5173}"
echo "工作目录: $(pwd)"
echo "正在启动: http://127.0.0.1:${PORT}/"
echo "（关闭本终端窗口即可停止服务）"
echo ""

"$PY" -m http.server "$PORT" &
SRV_PID=$!
sleep 0.6
open "http://127.0.0.1:${PORT}/" || true
wait "$SRV_PID"
