@echo off
REM 启动 Web 控制台 (Windows)

echo ========================================
echo RGV 自动化测试 Web 控制台
echo ========================================

REM 激活虚拟环境
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

REM 启动 Web 服务
python scripts/start_web.py

pause

