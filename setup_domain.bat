@echo off
set "domain=predictive-sales.local"
set "ip=127.0.0.1"
set "hosts=%windir%\System32\drivers\etc\hosts"

echo.
echo ========================================================
echo  Setting up custom domain: %domain%
echo ========================================================
echo.

:: Check for Admin privileges
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [ERROR] This script requires Administrator privileges.
    echo Right-click on this file and select "Run as administrator".
    pause
    exit /b
)

:: Backup hosts file
copy "%hosts%" "%hosts%.bak" >nul
if %errorLevel% equ 0 (
    echo [OK] Hosts file backed up to %hosts%.bak
) else (
    echo [ERROR] Failed to backup hosts file.
    pause
    exit /b
)

:: Check if domain already exists
findstr /C:"%domain%" "%hosts%" >nul
if %errorLevel% equ 0 (
    echo [INFO] Domain %domain% already exists in hosts file.
) else (
    echo. >> "%hosts%"
    echo %ip%       %domain% >> "%hosts%"
    echo [OK] Added %domain% to hosts file.
)

echo.
echo ========================================================
echo  SUCCESS!
echo  You can now access your dashboard at:
echo  http://%domain%:5000
echo ========================================================
echo.
pause
