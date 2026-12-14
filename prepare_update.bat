@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Prepare & Publish Fast Update (GitHub + Google Drive)
echo ============================================================
echo   Выпуск быстрого обновления кода (без пересборки .exe)
echo ============================================================
echo.
set "PY=py"
py --version >nul 2>&1
if errorlevel 1 (
    set "PY=python"
)
%PY% release_tool.py manifest --interactive --no-exe
if errorlevel 1 (
    echo [ERROR] Не удалось подготовить manifest.json.
    pause
    exit /b 1
)
echo.
set /p "DOPUSH=Сразу отправить обновление на GitHub (git commit + push)? [Y/n]: "
if /i "%DOPUSH%"=="n" goto manual_hint
if /i "%DOPUSH%"=="н" goto manual_hint
git --version >nul 2>&1
if errorlevel 1 (
    echo [WARN] Git не найден в PATH — отправьте файлы вручную.
    goto manual_hint
)
for /f "delims=" %%v in ('%PY% -c "import json; print(json.load(open('manifest.json', encoding='utf-8'))['app_version'])"') do set "NEWVER=%%v"
git add bss_value_inspector.pyw manifest.json
git commit -m "Release v%NEWVER%"
git push
if errorlevel 1 (
    echo [ERROR] Ошибка git push. Проверьте интернет или авторизацию gh auth status.
) else (
    echo.
    echo [ГОТОВО] Обновление v%NEWVER% опубликовано на GitHub!
    echo          У всех пользователей оно установится автоматически.
)
echo.
pause
exit /b 0

:manual_hint
echo.
echo [ГОТОВО] Что сделать дальше:
echo   1. Загрузите bss_value_inspector.pyw и manifest.json в GitHub.
echo   2. (По желанию, для резерва) Загрузите bss_value_inspector.pyw в Google Диск
echo      через "Управление версиями -> Загрузить новую версию".
echo.
pause
