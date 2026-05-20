"""
OCR модуль для сканированных PDF (опциональная функция)
Использует Tesseract OCR для распознавания текста с изображений
"""

import os
import tempfile
import subprocess
from typing import Optional, Tuple
import warnings

# Подавляем предупреждения PIL
warnings.filterwarnings("ignore", category=UserWarning)

def is_ocr_available() -> Tuple[bool, str]:
    """
    Проверяет доступность OCR компонентов
    Возвращает: (доступен_ли, сообщение)
    """
    # Проверяем Tesseract OCR
    try:
        result = subprocess.run(
            ['tesseract', '--version'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode != 0:
            return False, "Tesseract OCR не установлен"
    except FileNotFoundError:
        return False, "Tesseract OCR не найден. Установите: https://github.com/UB-Mannheim/tesseract/wiki"
    
    # Проверяем Python библиотеки
    try:
        import pytesseract
        from PIL import Image
        from pdf2image import convert_from_path
        return True, "OCR доступен"
    except ImportError as e:
        missing = str(e).split(" ")[-1]
        if "pytesseract" in missing:
            return False, "Установите: pip install pytesseract"
        elif "PIL" in missing or "Pillow" in missing:
            return False, "Установите: pip install pillow"
        elif "pdf2image" in missing:
            return False, "Установите: pip install pdf2image"
        else:
            return False, f"Установите недостающие библиотеки: {missing}"

def extract_text_with_ocr(filepath: str, lang: str = 'rus+eng', max_pages: int = 20) -> Tuple[Optional[str], str]:
    """
    Извлекает текст из сканированного PDF через OCR
    Возвращает: (текст, сообщение)
    """
    ocr_available, message = is_ocr_available()
    if not ocr_available:
        return None, message
    
    try:
        import pytesseract
        from pdf2image import convert_from_path
        from PIL import Image
        
        print(f"[OCR] Начинаю обработку: {os.path.basename(filepath)}")
        
        # Конвертируем PDF в изображения
        images = convert_from_path(
            filepath,
            dpi=300,  # Высокое DPI для качественного распознавания
            thread_count=2,
            first_page=1,
            last_page=min(max_pages, 50)  # Ограничиваем количество страниц
        )
        
        if not images:
            return None, "Не удалось конвертировать PDF в изображения"
        
        print(f"[OCR] Конвертировано {len(images)} страниц")
        
        text_parts = []
        processed_pages = 0
        
        for i, image in enumerate(images):
            if processed_pages >= max_pages:
                text_parts.append(f"[... и еще {len(images) - max_pages} страниц]")
                break
            
            print(f"[OCR] Обработка страницы {i+1}/{len(images)}")
            
            # Преобразуем в RGB если нужно
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Улучшаем качество изображения для OCR
            # 1. Конвертируем в градации серого
            gray = image.convert('L')
            
            # 2. Повышаем контраст
            from PIL import ImageEnhance
            enhancer = ImageEnhance.Contrast(gray)
            enhanced = enhancer.enhance(2.0)  # Увеличиваем контраст
            
            # 3. Применяем OCR
            page_text = pytesseract.image_to_string(
                enhanced,
                lang=lang,  # Русский + английский
                config='--psm 3 --oem 3'  # Автоопределение структуры
            )
            
            if page_text and page_text.strip():
                # Очищаем текст
                cleaned_text = page_text.strip()
                cleaned_text = ' '.join(cleaned_text.split())  # Убираем лишние пробелы
                text_parts.append(f"=== Страница {i+1} (OCR) ===\n{cleaned_text}")
                processed_pages += 1
        
        if text_parts:
            result = "\n\n".join(text_parts)
            result += f"\n\n[Распознано через OCR: {processed_pages} страниц]"
            return result, "Успешно"
        else:
            return None, "OCR не смог распознать текст на изображениях"
            
    except Exception as e:
        error_msg = str(e)
        if "poppler" in error_msg.lower():
            return None, "Установите Poppler для pdf2image: Windows - скачайте с poppler.freedesktop.org, Linux - sudo apt-get install poppler-utils"
        else:
            return None, f"Ошибка OCR: {error_msg[:100]}"

def check_pdf_is_scanned(filepath: str, threshold: float = 0.1) -> Tuple[bool, str]:
    """
    Определяет, является ли PDF сканированным
    threshold: минимальная доля текста на странице
    """
    try:
        import pdfplumber
        
        with pdfplumber.open(filepath) as pdf:
            total_pages = len(pdf.pages)
            scanned_pages = 0
            
            # Проверяем первые 5 страниц
            check_pages = min(5, total_pages)
            
            for i in range(check_pages):
                page = pdf.pages[i]
                
                # Пробуем извлечь текст
                text = page.extract_text()
                text_length = len(text.strip()) if text else 0
                
                # Проверяем есть ли изображения
                has_images = bool(page.images)
                
                # Если мало текста И есть изображения - вероятно сканированная
                if text_length < 100 and has_images:
                    scanned_pages += 1
            
            scanned_ratio = scanned_pages / check_pages if check_pages > 0 else 0
            
            if scanned_ratio >= threshold:
                return True, f"Вероятно сканированный PDF ({int(scanned_ratio*100)}% страниц без текста)"
            else:
                return False, f"Текстовый PDF ({int((1-scanned_ratio)*100)}% страниц с текстом)"
                
    except Exception:
        return False, "Не удалось определить тип PDF"