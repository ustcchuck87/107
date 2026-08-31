@echo off
rem Kexiaozhu (campus assistant) one-click starter for Windows.
rem ASCII-only file: cmd.exe decodes .bat with the system codepage,
rem so any non-ASCII text would be garbled and executed as junk.
chcp 65001 >nul
cd /d %~dp0
set PYTHONIOENCODING=utf-8

if not exist ".venv" (
  echo [1/2] Creating virtual env...
  python -m venv .venv
  echo [2/2] Installing dependencies...
  .venv\Scripts\pip install -r requirements.txt
) else (
  echo [1/2] Virtual env already exists.
)

echo [2/2] Launching desktop GUI...
.venv\Scripts\python gui.py
