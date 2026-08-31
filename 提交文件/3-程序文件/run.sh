#!/usr/bin/env bash
# 科小助 一键启动（Linux / macOS）
# 与 run.bat（Windows）功能一致：自动建虚拟环境 -> 装依赖 -> 弹出桌面版 GUI。
# 无图形环境或缺少 tkinter 时自动切换为网页版（浏览器访问 http://localhost:8000）。
set -e
cd "$(dirname "$0")"
export PYTHONIOENCODING=utf-8

if [ ! -d ".venv" ]; then
  echo "[1/2] 创建虚拟环境..."
  python3 -m venv .venv
  echo "[2/2] 安装依赖..."
  ./.venv/bin/pip install -r requirements.txt
else
  echo "[1/2] 虚拟环境已存在"
fi

echo "[2/2] 启动桌面版 GUI..."
if ./.venv/bin/python -c "import tkinter" >/dev/null 2>&1; then
  exec ./.venv/bin/python gui.py
fi

echo "未检测到 tkinter，自动改用网页版：http://localhost:8000"
echo "（如需桌面版，Ubuntu/Debian 请先执行：sudo apt install python3-tk）"
exec ./.venv/bin/python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
