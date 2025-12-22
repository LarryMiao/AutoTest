@echo off
REM Generate Allure HTML Report for Windows

set RESULTS_DIR=%1
set REPORT_DIR=%2

if "%RESULTS_DIR%"=="" set RESULTS_DIR=reports\allure-results
if "%REPORT_DIR%"=="" set REPORT_DIR=reports\allure-report

REM Set Allure path
set ALLURE_HOME=D:\allure-2.35.1
set PATH=%ALLURE_HOME%\bin;%PATH%

echo Generating Allure report...
echo Results directory: %RESULTS_DIR%
echo Report directory: %REPORT_DIR%
echo Allure version:
allure --version
echo.

allure generate "%RESULTS_DIR%" -o "%REPORT_DIR%" --clean

if %errorlevel% equ 0 (
    echo.
    echo Report generated successfully: %REPORT_DIR%
    echo.
    echo To view the report, run:
    echo   allure open %REPORT_DIR%
) else (
    echo.
    echo Report generation failed
    echo.
    echo Please make sure Allure is installed:
    echo   scoop install allure
    echo   OR download from: https://github.com/allure-framework/allure2/releases
    exit /b 1
)

