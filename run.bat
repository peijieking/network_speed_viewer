@echo off
cd /d "%~dp0"
if not exist "venv" (
    echo 正在创建虚拟环境...
    python -m venv venv
)
echo 激活虚拟环境...
call venv\Scripts\activate
echo 启动应用程序...
python main.py
pause