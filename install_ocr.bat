@echo off
chcp 65001 >nul
echo Устанавливаю библиотеки для сканирования экрана (OCR)...
echo.
python -m pip install --upgrade pip
python -m pip install rapidocr-onnxruntime mss pillow
echo.
echo Готово! Теперь можно запускать bss_value_inspector.pyw
pause