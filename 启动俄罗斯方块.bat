@echo off
cd /d "%~dp0"
python tetris.py
if errorlevel 1 (
    echo.
    echo 运行失败！请检查是否已安装 Python 和 pygame。
    echo 安装 pygame 命令：pip install pygame
    echo.
    pause
)
