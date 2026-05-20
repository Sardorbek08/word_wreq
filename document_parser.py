"""
Модуль для парсинга текста из различных форматов документов.
Поддерживаемые форматы: .txt, .md, .html, .pdf, .docx, .csv, .rtf, .doc
С поддержкой OCR через portable Tesseract
"""

import os
import re
import csv
import subprocess
import sys
from typing import Optional, Tuple

# ========== НАСТРОЙКА TESSERACT PORTABLE ==========
def setup_tesseract_path():
    """Настраивает пути к portable Tesseract для exe и разработки"""
    
    # Определяем базовый путь
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        # Мы внутри собранного exe файла
        base_path = sys._MEIPASS
        is_exe = True
    else:
        # Режим разработки/скрипта
        base_path = os.path.dirname(os.path.abspath(__file__))
        is_exe = False
    
    # Список возможных путей к tesseract.exe
    possible_paths = [
        # 1. В папке проекта (portable)
        os.path.join(base_path, 'tesseract', 'tesseract.exe'),
        # 2. В родительской папке проекта
        os.path.join(os.path.dirname(base_path), 'tesseract', 'tesseract.exe'),
        # 3. Стандартные пути установки
        r'C:\Program Files\Tesseract-OCR\tesseract.exe',
        r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
        # 4. В PATH (если добавлен)
        'tesseract.exe'
    ]
    
    # Ищем tesseract.exe
    tesseract_exe = None
    for path in possible_paths:
        if os.path.exists(path):
            tesseract_exe = path
            print(f"[TESSERACT] Найден: {path}")
            break
    
    if not tesseract_exe:
        print("[TESSERACT] Не найден. OCR будет недоступен.")
        return False, "Tesseract не найден"
    
    # Настраиваем pytesseract
    try:
        import pytesseract
        pytesseract.pytesseract.tesseract_cmd = tesseract_exe
        
        # Настраиваем путь к tessdata
        tessdata_dir = os.path.join(os.path.dirname(tesseract_exe), 'tessdata')
        if os.path.exists(tessdata_dir):
            os.environ['TESSDATA_PREFIX'] = tessdata_dir
            print(f"[TESSERACT] tessdata: {tessdata_dir}")
        
        # Проверяем работу
        try:
            subprocess.run([tesseract_exe, '--version'], capture_output=True, timeout=2)
            print("[TESSERACT] Проверка успешна")
            return True, f"Tesseract готов: {tesseract_exe}"
        except:
            return True, f"Tesseract найден, но не запускается: {tesseract_exe}"
            
    except ImportError:
        return False, "pytesseract не установлен"

# Инициализируем Tesseract при импорте модуля
OCR_AVAILABLE, OCR_MESSAGE = setup_tesseract_path()
print(f"[OCR] Доступность: {OCR_AVAILABLE}, Сообщение: {OCR_MESSAGE}")

# ========== ОСНОВНОЙ КОД ПАРСЕРА ==========
# Импорты с обработкой отсутствующих библиотек
try:
    import pdfplumber
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False

try:
    from docx import Document
    DOCX_SUPPORT = True
except ImportError:
    DOCX_SUPPORT = False

try:
    from striprtf.striprtf import rtf_to_text
    RTF_SUPPORT = True
except ImportError:
    RTF_SUPPORT = False

# Расширения файлов по категориям
TEXT_EXTENSIONS = {'.txt', '.md', '.csv', '.rtf'}
DOCUMENT_EXTENSIONS = {'.docx', '.doc', '.pdf', '.html', '.htm'}
ALL_SUPPORTED_EXTENSIONS = TEXT_EXTENSIONS.union(DOCUMENT_EXTENSIONS)

def get_file_info(filepath: str) -> Tuple[str, str]:
    """Возвращает расширение и MIME-тип файла"""
    ext = os.path.splitext(filepath)[1].lower()
    mime_map = {
        '.txt': 'text/plain',
        '.md': 'text/markdown',
        '.html': 'text/html',
        '.htm': 'text/html',
        '.pdf': 'application/pdf',
        '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        '.doc': 'application/msword',
        '.csv': 'text/csv',
        '.rtf': 'application/rtf',
    }
    mime = mime_map.get(ext, 'application/octet-stream')
    return ext, mime

def parse_text_file(filepath: str) -> str:
    """Чтение простых текстовых файлов"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    except UnicodeDecodeError:
        with open(filepath, 'r', encoding='cp1251', errors='ignore') as f:
            return f.read()

def parse_markdown(filepath: str) -> str:
    """Чтение markdown файлов"""
    return parse_text_file(filepath)

def parse_html_file(filepath: str) -> str:
    """Парсинг HTML файлов"""
    from bs4 import BeautifulSoup
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            html_content = f.read()
        soup = BeautifulSoup(html_content, 'html.parser')
        
        for element in soup(['script', 'style', 'noscript', 'header', 'footer', 'nav', 'svg']):
            element.decompose()
        
        text = soup.get_text(separator=' ', strip=True)
        return text
    except Exception as e:
        return f"[Ошибка при чтении HTML: {e}]"

def extract_text_with_ocr(pdf_path: str, max_pages: int = 20) -> Tuple[Optional[str], str]:
    """Извлекает текст из PDF через OCR (PyMuPDF версия)"""
    try:
        import fitz  # PyMuPDF
        import pytesseract
        from PIL import Image
        import io
        
        print(f"[OCR] Начинаю обработку через PyMuPDF: {os.path.basename(pdf_path)}")
        
        # Открываем PDF
        doc = fitz.open(pdf_path)
        total_pages = min(len(doc), max_pages)
        
        print(f"[OCR] Страниц для обработки: {total_pages}")
        
        text_parts = []
        
        for i in range(total_pages):
            print(f"[OCR] Страница {i+1}/{total_pages}...")
            
            # Рендерим страницу как изображение
            page = doc[i]
            # Matrix(x_scale, y_scale) - увеличение для качества
            mat = fitz.Matrix(2.0, 2.0)  # 2x увеличение
            pix = page.get_pixmap(matrix=mat, alpha=False)
            
            # Конвертируем в PIL Image
            img_data = pix.tobytes("ppm")
            image = Image.open(io.BytesIO(img_data))
            
            # Преобразуем для OCR
            gray = image.convert('L')
            
            # Распознаем текст
            page_text = pytesseract.image_to_string(gray, lang='rus+eng')
            
            if page_text.strip():
                text_parts.append(f"=== Страница {i+1} ===\n{page_text.strip()}")
        
        doc.close()
        
        if text_parts:
            result = "\n\n".join(text_parts)
            result += f"\n\n[Распознано через OCR: {len(text_parts)}/{total_pages} страниц]"
            return result, "Успешно"
        else:
            return None, "Не удалось распознать текст"
            
    except ImportError as e:
        return None, f"Установите PyMuPDF: pip install PyMuPDF"
    except Exception as e:
        return None, f"Ошибка: {str(e)}"

def parse_pdf(filepath: str, use_ocr: bool = False) -> str:
    """Парсинг PDF файлов с опцией OCR"""
    if not PDF_SUPPORT:
        return "[PDF парсинг не доступен. Установите pdfplumber: pip install pdfplumber]"
    
    try:
        # Проверяем базовые вещи
        file_size = os.path.getsize(filepath)
        if file_size < 100:
            return "[PDF файл слишком маленький (<100 байт), возможно поврежден]"
        
        # Проверяем сигнатуру PDF
        with open(filepath, 'rb') as f:
            first_bytes = f.read(10)
            if b'%PDF' not in first_bytes:
                return "[Файл не является PDF (отсутствует сигнатура %PDF)]"
        
        text_parts = []
        pages_with_text = 0
        total_pages = 0
        extracted_text_length = 0  # Общая длина извлеченного текста
        
        try:
            with pdfplumber.open(filepath) as pdf:
                total_pages = len(pdf.pages)
                
                # Ограничиваем для больших документов
                max_pages = min(total_pages, 100)
                
                for i, page in enumerate(pdf.pages[:max_pages]):
                    page_text = None
                    
                    # Метод 1: Стандартное извлечение текста
                    try:
                        page_text = page.extract_text()
                    except:
                        pass
                    
                    # Метод 2: Если мало текста, пробуем extract_words
                    if not page_text or len(page_text.strip()) < 20:
                        try:
                            words = page.extract_words()
                            if words:
                                # Сортируем слова по положению на странице
                                words_sorted = sorted(words, key=lambda w: (w['top'], w['x0']))
                                page_text = " ".join([w['text'] for w in words_sorted])
                        except:
                            pass
                    
                    # Метод 3: Пробуем с layout=True
                    if not page_text or len(page_text.strip()) < 20:
                        try:
                            page_text = page.extract_text(layout=True, x_tolerance=2, y_tolerance=2)
                        except:
                            pass
                    
                    if page_text and page_text.strip():
                        pages_with_text += 1
                        # Убираем лишние пробелы
                        cleaned_text = re.sub(r'\s+', ' ', page_text.strip())
                        extracted_text_length += len(cleaned_text)
                        text_parts.append(f"=== Страница {i+1} ===\n{cleaned_text}")
                    else:
                        # Проверяем есть ли изображения на странице
                        if hasattr(page, 'images') and page.images:
                            text_parts.append(f"[Страница {i+1}: содержит изображения, текст не извлечен]")
                        else:
                            text_parts.append(f"[Страница {i+1}: текст не найден]")
                
                if max_pages < total_pages:
                    text_parts.append(f"[... и еще {total_pages - max_pages} страниц]")
        
        except Exception as open_error:
            error_msg = str(open_error)
            if "encrypted" in error_msg.lower():
                return "[PDF зашифрован или защищен паролем]"
            elif "not a pdf" in error_msg.lower():
                return "[Файл не является PDF документом]"
            else:
                return f"[Ошибка открытия PDF: {error_msg[:150]}]"
        
        # ========== ВАЖНОЕ ИЗМЕНЕНИЕ: Принудительный OCR при включенной опции ==========
        
        # Если пользователь явно включил OCR
        if use_ocr and OCR_AVAILABLE:
            print(f"[INFO] Пользователь включил OCR для файла: {os.path.basename(filepath)}")
            print(f"[INFO] Извлечено обычным способом: {pages_with_text}/{total_pages} стр., {extracted_text_length} символов")
            
            # Проверяем, достаточно ли текста извлечено
            avg_text_per_page = extracted_text_length / total_pages if total_pages > 0 else 0
            
            # Если в среднем меньше 50 символов на страницу или менее 20% страниц с текстом
            if avg_text_per_page < 50 or (pages_with_text / total_pages) < 0.2:
                print(f"[INFO] Текста мало (в среднем {avg_text_per_page:.1f} симв/стр), применяю OCR...")
                
                # Пробуем OCR
                ocr_text, ocr_message = extract_text_with_ocr(filepath, max_pages=20)
                
                if ocr_text:
                    print(f"[INFO] OCR успешно распознал текст: {len(ocr_text)} символов")
                    return ocr_text
                else:
                    print(f"[INFO] OCR не удался: {ocr_message}")
                    # Возвращаем то, что есть, с информацией об OCR
                    if text_parts:
                        result = "\n\n".join(text_parts)
                        result += f"\n\n[OCR не удался: {ocr_message}. Использован извлеченный текст]"
                        return result
            else:
                # Текста достаточно, не применяем OCR
                print(f"[INFO] Текста достаточно ({avg_text_per_page:.1f} симв/стр), OCR не применяется")
                if text_parts:
                    result = "\n\n".join(text_parts)
                    result += f"\n\n[Извлечено: {pages_with_text}/{total_pages} страниц. OCR не применялся, так как текст уже присутствует]"
                    return result
        
        # Старая логика для случаев, когда OCR не включен или недоступен
        if pages_with_text == 0 and total_pages > 0:
            # Это скорее всего сканированный PDF
            ocr_info = ""
            if OCR_AVAILABLE:
                ocr_info = " Включите опцию OCR для сканированных PDF."
            else:
                ocr_info = " Для OCR установите pytesseract и Tesseract OCR."
            
            return f"[PDF сканированный (изображения).{ocr_info} Файл: {total_pages} стр., {file_size/1024/1024:.1f} МБ]"
        
        if text_parts:
            result = "\n\n".join(text_parts)
            # Итоговая статистика
            result += f"\n\n[Извлечено: {pages_with_text}/{total_pages} страниц с текстом, {extracted_text_length} символов]"
            return result
        else:
            return "[Не удалось извлечь текст из PDF]"
            
    except Exception as e:
        return f"[Ошибка при обработке PDF: {str(e)[:200]}]"

def parse_docx(filepath: str) -> str:
    """Парсинг DOCX файлов"""
    if not DOCX_SUPPORT:
        return "[DOCX парсинг не доступен. Установите python-docx: pip install python-docx]"
    
    try:
        doc = Document(filepath)
        text_parts = []
        
        # Основной текст из параграфов
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text)
        
        # Текст из таблиц
        for table in doc.tables:
            for row in table.rows:
                row_texts = []
                for cell in row.cells:
                    if cell.text.strip():
                        row_texts.append(cell.text.strip())
                if row_texts:
                    text_parts.append(" | ".join(row_texts))
        
        if text_parts:
            return "\n".join(text_parts)
        else:
            return "[DOCX файл пуст или не содержит извлекаемого текста]"
    except Exception as e:
        return f"[Ошибка при чтении DOCX: {e}]"

def parse_doc(filepath: str) -> str:
    """Парсинг старых .doc файлов через antiword (если установлен)"""
    # Проверяем наличие antiword в системе
    try:
        result = subprocess.run(
            ['antiword', filepath],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='ignore',
            timeout=10
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout
        else:
            return "[Не удалось распарсить .doc файл. Установите antiword]"
    except FileNotFoundError:
        return "[Для чтения .doc файлов установите antiword: Windows - скачайте antiword, Linux - sudo apt-get install antiword]"
    except Exception as e:
        return f"[Ошибка при чтении .doc: {e}]"

def parse_csv(filepath: str) -> str:
    """Парсинг CSV файлов - извлекаем текст из всех ячеек"""
    try:
        text_parts = []
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            # Автоопределение разделителя
            sample = f.read(1024)
            f.seek(0)
            
            # Пробуем разные разделители
            delimiters = [',', ';', '\t', '|']
            delimiter = ','
            
            for d in delimiters:
                if d in sample:
                    delimiter = d
                    break
            
            reader = csv.reader(f, delimiter=delimiter)
            for row in reader:
                # Объединяем все ячейки строки
                row_text = ' '.join([cell.strip() for cell in row if cell.strip()])
                if row_text:
                    text_parts.append(row_text)
        
        if text_parts:
            return "\n".join(text_parts)
        else:
            return "[CSV файл пуст или не содержит текста]"
    except Exception as e:
        return f"[Ошибка при чтении CSV: {e}]"

def parse_rtf(filepath: str) -> str:
    """Парсинг RTF файлов"""
    if not RTF_SUPPORT:
        return "[RTF парсинг не доступен. Установите striprtf: pip install striprtf]"
    
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            rtf_content = f.read()
        text = rtf_to_text(rtf_content)
        if text.strip():
            return text
        else:
            return "[RTF файл пуст или не содержит текста]"
    except Exception as e:
        return f"[Ошибка при чтении RTF: {e}]"

def parse_document(filepath: str, use_ocr: bool = False) -> Tuple[str, str, Optional[str]]:
    """
    Основная функция парсинга документа
    
    Возвращает:
    - extracted_text: извлеченный текст
    - filename: имя файла
    - error: сообщение об ошибке (если есть)
    """
    if not os.path.exists(filepath):
        return "", "", f"Файл не найден: {filepath}"
    
    ext, mime = get_file_info(filepath)
    filename = os.path.basename(filepath)
    file_size = os.path.getsize(filepath)
    
    # Быстрая проверка на пустой файл
    if file_size == 0:
        return "", filename, "Файл пуст (0 байт)"
    
    try:
        if ext == '.txt':
            text = parse_text_file(filepath)
        elif ext == '.md':
            text = parse_markdown(filepath)
        elif ext in ['.html', '.htm']:
            text = parse_html_file(filepath)
        elif ext == '.pdf':
            text = parse_pdf(filepath, use_ocr=use_ocr)
        elif ext == '.docx':
            text = parse_docx(filepath)
        elif ext == '.doc':
            text = parse_doc(filepath)
        elif ext == '.csv':
            text = parse_csv(filepath)
        elif ext == '.rtf':
            text = parse_rtf(filepath)
        else:
            return "", filename, f"Неподдерживаемый формат: {ext}"
        
        # Проверяем результат парсинга
        if text and text.startswith('[') and text.endswith(']'):
            # Это сообщение об ошибке от парсера
            return "", filename, text
        
        # Очистка текста
        if text and not text.startswith('['):
            # Удаляем лишние пробелы и пустые строки
            text = re.sub(r'\s+', ' ', text)
            text = text.strip()
        
        # Проверяем что текст не пустой
        if not text or len(text.strip()) < 10:
            return "", filename, f"Из файла извлечено слишком мало текста (<10 символов). Файл: {file_size} байт"
        
        return text, filename, None
        
    except Exception as e:
        return "", filename, f"Ошибка при обработке файла: {str(e)}"

def get_supported_extensions() -> list:
    """Возвращает список поддерживаемых расширений"""
    extensions = []
    for ext in ALL_SUPPORTED_EXTENSIONS:
        extensions.append(ext)
    return sorted(extensions)

def check_dependencies() -> dict:
    """Проверяет доступность зависимостей"""
    deps = {
        'pdfplumber': PDF_SUPPORT,
        'python-docx': DOCX_SUPPORT,
        'striprtf': RTF_SUPPORT,
        'ocr_available': OCR_AVAILABLE,
        'ocr_message': OCR_MESSAGE,
    }
    
    # Проверяем antiword для .doc
    try:
        subprocess.run(['antiword', '--version'], capture_output=True, timeout=2)
        deps['antiword'] = True
    except:
        deps['antiword'] = False
    
    return deps