@echo off
setlocal
cd /d "%~dp0"

echo Cleaning up WorldClockOverlay...

reg query "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "WorldClockOverlay" >nul 2>nul
if not errorlevel 1 (
    reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "WorldClockOverlay" /f >nul 2>nul
    if errorlevel 1 (
        echo Failed to remove autostart entry.
    ) else (
        echo Autostart entry removed.
    )
) else (
    echo No autostart entry found.
)

if exist "dist\WorldClockOverlay.exe" (
    del /F /Q "dist\WorldClockOverlay.exe" >nul 2>nul
)

if exist build (
    rmdir /S /Q build >nul 2>nul
)

if exist *.spec (
    del /F /Q *.spec >nul 2>nul
)

rem PyInstaller also leaves unpacked files under dist. Delete those, and keep
rem dist\config.json and the source config.json. Both hold the user's clocks.
if exist dist (
    for %%F in (dist\*) do (
        if /I not "%%~nxF"=="config.json" del /F /Q "%%F" >nul 2>nul
    )
    for /D %%D in (dist\*) do rmdir /S /Q "%%D" >nul 2>nul
)

echo.
echo Cleanup complete. Your configuration was kept:
echo   config.json
echo   dist\config.json
pause
