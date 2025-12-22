@echo off
REM Windows 快速启动脚本

echo ========================================
echo RGV 自动化测试系统 - 快速启动
echo ========================================

REM 检查虚拟环境
if not exist "venv" (
    echo 创建虚拟环境...
    python -m venv venv
)

REM 激活虚拟环境
echo 激活虚拟环境...
call venv\Scripts\activate.bat

REM 安装依赖
echo 检查依赖...
pip install -q -r requirements.txt

REM 创建必要的目录
if not exist "logs" mkdir logs
if not exist "reports\allure-results" mkdir reports\allure-results
if not exist "reports\allure-report" mkdir reports\allure-report

echo.
echo 环境准备完成！
echo.
echo 快速命令:
echo   pytest -q -m smoke --alluredir=reports/allure-results tests/
echo   python scripts/run_cli.py --help
echo.
pause

