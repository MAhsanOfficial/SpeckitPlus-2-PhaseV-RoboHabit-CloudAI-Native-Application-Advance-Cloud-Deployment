@echo off
REM ============================================
REM Phase V - One-Click Deployment
REM ============================================
REM Double-click this file to deploy Phase V

echo ============================================
echo Phase V - Redpanda Cloud Deployment
echo ============================================
echo.

REM Check if Docker is running
docker ps >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Docker is not running!
    echo.
    echo Please start Docker Desktop first:
    echo 1. Press Windows key
    echo 2. Type "Docker Desktop"
    echo 3. Open Docker Desktop
    echo 4. Wait 2-3 minutes until it's running
    echo 5. Run this script again
    echo.
    pause
    exit /b 1
)

echo [OK] Docker is running
echo.

REM Run PowerShell deployment script
echo Starting deployment...
echo.
powershell -ExecutionPolicy Bypass -File "%~dp0DEPLOY-PHASE-V.ps1"

if %errorlevel% equ 0 (
    echo.
    echo ============================================
    echo Deployment completed successfully!
    echo ============================================
) else (
    echo.
    echo ============================================
    echo Deployment failed! Check errors above.
    echo ============================================
)

echo.
pause
