@echo off
echo ========================================
echo   УСТАНОВКА WORDFREQ С OCR
echo ========================================
echo.

echo 1. Проверяю Python...
python --version
if errorlevel 1 (
    echo ❌ Python не найден! Установите Python 3.8+
    pause
    exit /b 1
)

echo.
echo 2. Устанавливаю зависимости...
pip install -r requirements.txt
if errorlevel 1 (
    echo ❌ Ошибка установки зависимостей
    pause
    exit /b 1
)

echo.
echo 3. Проверяю установку библиотек...
python -c "import pdfplumber, docx, striprtf, pytesseract, pdf2image, PIL, PyQt5, webview; print('✅ Все библиотеки установлены')"
if errorlevel 1 (
    echo ❌ Ошибка импорта библиотек
    pause
    exit /b 1
)

echo.
echo 4. Инструкция по установке Tesseract OCR:
echo    -----------------------------------------
echo    1. Скачайте Tesseract с: 
echo       https://github.com/UB-Mannheim/tesseract/wiki
echo.
echo    2. Установите в папку: %CD%\tesseract\
echo.
echo    3. При установке выберите:
echo       • "Add to PATH for current user"
echo       • Языки: English, Russian
echo    -----------------------------------------
echo.
echo    Установите Tesseract, затем нажмите Enter...
pause

echo.
echo 5. Проверяю Tesseract...
tesseract --version
if errorlevel 1 (
    echo ❌ Tesseract не найден в PATH
    echo    Убедитесь что выбрали "Add to PATH"
    pause
)

echo.
echo 6. Запускаю тестовую программу...
echo    Если все установлено правильно, откроется WordFreq
python main.py

echo.
echo ========================================
echo   УСТАНОВКА ЗАВЕРШЕНА!
echo ========================================
echo.
echo 📁 Для сборки exe запустите: python build_exe.py
echo 🎯 Для запуска программы: python main.py
echo.
pause