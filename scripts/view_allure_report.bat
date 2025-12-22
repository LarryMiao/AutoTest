@echo off
REM Open Allure Report in Browser

set ALLURE_HOME=D:\allure-2.35.1
set PATH=%ALLURE_HOME%\bin;%PATH%

set REPORT_DIR=%1
if "%REPORT_DIR%"=="" set REPORT_DIR=reports\allure-report

echo Opening Allure report...
echo Report directory: %REPORT_DIR%
echo.

REM Check if report exists
if not exist "%REPORT_DIR%\index.html" (
    echo Error: Report not found in %REPORT_DIR%
    echo Please generate report first: .\scripts\generate_allure.bat
    pause
    exit /b 1
)

REM Open with allure serve (starts a web server)
allure open "%REPORT_DIR%"


