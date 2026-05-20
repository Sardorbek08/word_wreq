"""
Скрипт для создания WordFreq.exe с поддержкой OCR
Включает portable Tesseract в сборку
"""

import os
import sys
import shutil
import subprocess
import PyInstaller.__main__

def check_tesseract():
    """Проверяет наличие portable Tesseract"""
    tesseract_dir = "tesseract"
    if not os.path.exists(tesseract_dir):
        print("❌ Папка tesseract не найдена!")
        print("\n📥 Установите portable Tesseract:")
        print("1. Скачайте с: https://github.com/UB-Mannheim/tesseract/wiki")
        print("2. Установите в папку проекта: Py_Native/tesseract/")
        print("3. Выберите опцию 'Add to PATH for current user'")
        print("4. Выберите языки: English, Russian")
        return False
    
    tesseract_exe = os.path.join(tesseract_dir, "tesseract.exe")
    if not os.path.exists(tesseract_exe):
        print(f"❌ tesseract.exe не найден в {tesseract_dir}")
        return False
    
    tessdata_dir = os.path.join(tesseract_dir, "tessdata")
    if not os.path.exists(tessdata_dir):
        print(f"❌ Папка tessdata не найдена в {tesseract_dir}")
        return False
    
    print(f"✅ Portable Tesseract найден: {tesseract_exe}")
    return True

def build_exe():
    """Собирает exe файл"""
    
    print("🔨 Начинаю сборку WordFreq.exe...")
    
    # Проверяем зависимости
    try:
        import pdfplumber, docx, striprtf, pytesseract, pdf2image, PIL, PyQt5, webview
        print("✅ Все библиотеки установлены")
    except ImportError as e:
        print(f"❌ Не хватает библиотеки: {e}")
        print("   Установите: pip install -r requirements.txt")
        return
    
    # Проверяем Tesseract
    if not check_tesseract():
        return
    
    # Очищаем предыдущие сборки
    for folder in ['build', 'dist']:
        if os.path.exists(folder):
            shutil.rmtree(folder)
            print(f"🗑️ Удалена папка {folder}")
    
    # Создаем spec файл для PyInstaller
    spec_content = '''
# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all, collect_data_files
import os

# Данные для включения в exe
datas = []

# Добавляем папку web
web_dir = 'web'
if os.path.exists(web_dir):
    for root, dirs, files in os.walk(web_dir):
        for file in files:
            full_path = os.path.join(root, file)
            rel_path = os.path.relpath(root, '.')
            datas.append((full_path, rel_path))

# Добавляем папку tesseract (portable OCR)
tesseract_dir = 'tesseract'
if os.path.exists(tesseract_dir):
    for root, dirs, files in os.walk(tesseract_dir):
        for file in files:
            full_path = os.path.join(root, file)
            rel_path = os.path.relpath(root, '.')
            datas.append((full_path, rel_path))

# Скрытые импорты
hiddenimports = [
    'webview.platforms.qt',
    'PyQt5.QtCore',
    'PyQt5.QtGui', 
    'PyQt5.QtWidgets',
    'PyQt5.QtWebEngineWidgets',
    'pdfplumber',
    'docx',
    'striprtf',
    'pytesseract',
    'PIL',
    'pdf2image',
    'cffi',
    'cryptography',
    'bs4',
    'requests',
    'urllib3',
    'PyPDF2',
    'pdfminer',
    'pdfminer.high_level',
    'pdfminer.layout',
]

# Отключить консоль
console = False

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=1,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='WordFreq',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=console,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='icon.ico' if os.path.exists('icon.ico') else None,
)
'''
    
    # Сохраняем spec файл
    with open('WordFreq.spec', 'w', encoding='utf-8') as f:
        f.write(spec_content)
    
    print("📄 Создан spec файл")
    
    # Запускаем PyInstaller
    try:
        print("🚀 Запускаю PyInstaller...")
        subprocess.run([
            'pyinstaller',
            'WordFreq.spec',
            '--clean',
            '--noconfirm',
            '--log-level=WARN'
        ], check=True)
        
        print("\n" + "="*50)
        print("✅ СБОРКА ЗАВЕРШЕНА УСПЕШНО!")
        print("="*50)
        
        exe_path = os.path.join('dist', 'WordFreq.exe')
        if os.path.exists(exe_path):
            size_mb = os.path.getsize(exe_path) / (1024 * 1024)
            print(f"📁 Файл: {exe_path}")
            print(f"📊 Размер: {size_mb:.1f} МБ")
            print("\n🎯 Запустите программу: dist\\WordFreq.exe")
            
            # Проверяем содержимое exe
            print("\n📦 Включено в exe:")
            print("   • Весь код Python")
            print("   • Web интерфейс (HTML/CSS/JS)")
            print("   • Portable Tesseract OCR")
            print("   • Все зависимости (PyQt5, pdfplumber и др.)")
            
        else:
            print("❌ Ошибка: exe файл не создан")
            
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка PyInstaller: {e}")
    except Exception as e:
        print(f"❌ Неизвестная ошибка: {e}")
    
    finally:
        # Удаляем временные файлы
        if os.path.exists('WordFreq.spec'):
            os.remove('WordFreq.spec')

if __name__ == "__main__":
    print("="*60)
    print("🔧 СБОРЩИК WORDFREQ.EXE С ПОДДЕРЖКОЙ OCR")
    print("="*60)
    
    build_exe()
    
    input("\nНажмите Enter для выхода...")