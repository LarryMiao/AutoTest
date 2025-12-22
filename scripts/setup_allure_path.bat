@echo off
REM Add Allure to System PATH
REM Run this as Administrator

echo ==================================================
echo Setting up Allure PATH
echo ==================================================

set ALLURE_PATH=D:\allure-2.35.1\bin

echo.
echo Adding Allure to PATH: %ALLURE_PATH%
echo.

REM Add to User PATH (permanent)
for /f "skip=2 tokens=3*" %%a in ('reg query HKCU\Environment /v PATH') do set "USER_PATH=%%b"
setx PATH "%USER_PATH%;%ALLURE_PATH%"

echo.
echo Done! Please close and reopen your terminal/PowerShell window.
echo Then test with: allure --version
echo.

pause

