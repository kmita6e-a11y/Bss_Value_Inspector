@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Build BSS Value Inspector EXE (GitHub + Google Drive)
echo ============================================================
echo   Сборка вечного BSS_Value_Inspector.exe (Лаунчер v2.0)
echo ============================================================
echo.
set "PY=py"
py --version >nul 2>&1
if errorlevel 1 (
    python --version >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] Python не найден. Установите Python 3.10+.
        pause
        exit /b 1
    )
    set "PY=python"
)
%PY% release_tool.py build
if errorlevel 1 (
    echo.
    echo [ERROR] Сборка завершилась с ошибкой.
) else (
    echo.
    echo [OK] BSS_Value_Inspector.exe и manifest.json готовы!
    echo      Отправьте друзьям BSS_Value_Inspector.exe 1 раз —
    echo      дальше он будет сам обновлять и код, и сам .exe.
)
echo.
pause
