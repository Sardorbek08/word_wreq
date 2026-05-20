# auto-generated file: all_files.py
files = {
    "document_parser.py": """""" + '"""' + """
Модуль для парсинга текста из различных форматов документов.
Поддерживаемые форматы: .txt, .md, .html, .pdf, .docx, .csv, .rtf, .doc
С поддержкой OCR через portable Tesseract
""" + '"""' + """

import os
import re
import csv
import subprocess
import sys
from typing import Optional, Tuple

# ========== НАСТРОЙКА TESSERACT PORTABLE ==========
def setup_tesseract_path():
    """ + '"""' + """Настраивает пути к portable Tesseract для exe и разработки""" + '"""' + """
    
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
    """ + '"""' + """Возвращает расширение и MIME-тип файла""" + '"""' + """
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
    """ + '"""' + """Чтение простых текстовых файлов""" + '"""' + """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    except UnicodeDecodeError:
        with open(filepath, 'r', encoding='cp1251', errors='ignore') as f:
            return f.read()

def parse_markdown(filepath: str) -> str:
    """ + '"""' + """Чтение markdown файлов""" + '"""' + """
    return parse_text_file(filepath)

def parse_html_file(filepath: str) -> str:
    """ + '"""' + """Парсинг HTML файлов""" + '"""' + """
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
    """ + '"""' + """Извлекает текст из PDF через OCR (PyMuPDF версия)""" + '"""' + """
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
    """ + '"""' + """Парсинг PDF файлов с опцией OCR""" + '"""' + """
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
    """ + '"""' + """Парсинг DOCX файлов""" + '"""' + """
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
    """ + '"""' + """Парсинг старых .doc файлов через antiword (если установлен)""" + '"""' + """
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
    """ + '"""' + """Парсинг CSV файлов - извлекаем текст из всех ячеек""" + '"""' + """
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
    """ + '"""' + """Парсинг RTF файлов""" + '"""' + """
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
    """ + '"""' + """
    Основная функция парсинга документа
    
    Возвращает:
    - extracted_text: извлеченный текст
    - filename: имя файла
    - error: сообщение об ошибке (если есть)
    """ + '"""' + """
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
    """ + '"""' + """Возвращает список поддерживаемых расширений""" + '"""' + """
    extensions = []
    for ext in ALL_SUPPORTED_EXTENSIONS:
        extensions.append(ext)
    return sorted(extensions)

def check_dependencies() -> dict:
    """ + '"""' + """Проверяет доступность зависимостей""" + '"""' + """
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
    
    return deps""",
    "main.py": """import json
import re
import os
import tempfile
from collections import Counter
from typing import List, Dict, Any, Optional

import webview
import requests
from bs4 import BeautifulSoup

# Импортируем наш парсер документов
from document_parser import parse_document, get_supported_extensions, check_dependencies

# ------------------ Стоп-слова (служебные слова) ------------------
STOPWORDS = {
    'ru': {'есть','и','в','во','не','что','он','на','я','с','со','как','а','то',
           'все','она','так','его','но','да','ты','к','у','же','вы','за','бы',
           'по','только','ее','мне','было','онo','они','этот','того','этого',
           'когда','под','при','из','от','для','про','ни','или','это','там','здесь',
           'их', 'меня', 'я'},
    'en': {'the','be','to','of','and','a','in','that','have','i','it','for','not',
           'on','with','he','as','you','do','at','this','but','his','by','from',
           'they','we','say','her','she','or','an','will','my','one','all','would',
           'there','their'},
    'kk': {'және','бірақ','мен','сіз','ол','бұл','не','бар','менің','сол','тағы',
           'үшін','немесе','да','оны','де','онан','ішінде'},
    'uz': {'va','lekin','men','sen','u','bu','qachon','qanday','bilan','uchun',
           'yoki','shuningdek','emas','unda','uning'}
}

DEFAULT_LANG = 'ru'

# ------------------ Утилиты ------------------

def fetch_text_from_url(url: str, timeout: int = 15) -> str:
    """ + '"""' + """
    Скачиваем страницу и извлекаем текст.
    Если текст слишком короткий, выводим подсказку о динамическом контенте.
    """ + '"""' + """
    headers = {
        'User-Agent': ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                       'AppleWebKit/537.36 (KHTML, like Gecko) '
                       'Chrome/142.0.0.0 Safari/537.36')
    }
    try:
        resp = requests.get(url, headers=headers, timeout=timeout)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, 'html.parser')
        # удаляем скрипты, стили и ненужные элементы
        for s in soup(['script', 'style', 'noscript', 'header', 'footer', 'nav', 'svg']):
            s.extract()
        text = soup.get_text(separator=' ', strip=True)
        if len(text) < 50:
            text += "\n[Динамический контент не извлечён — нужен рендер JS]"
        return text
    except Exception as e:
        return f"[Ошибка при загрузке URL: {e}]"

def normalize_and_tokenize(text: str) -> List[str]:
    """ + '"""' + """Приведение текста к нижнему регистру и токенизация (Unicode-буквы).""" + '"""' + """
    text = text.lower()
    text = re.sub(r"[\u00A0\u2000-\u200B]+", ' ', text)
    text = re.sub(r'https?://\S+|www\.\S+|\S+@\S+', ' ', text)
    tokens = re.findall(r"[^\W\d_]+", text, flags=re.UNICODE)
    return tokens

def filter_stopwords(tokens: List[str], lang: str) -> List[str]:
    """ + '"""' + """Фильтрация служебных слов.""" + '"""' + """
    stopset = STOPWORDS.get((lang or DEFAULT_LANG).lower(), set())
    return [t for t in tokens if t not in stopset]

def get_top_frequencies(tokens: List[str], top_n: int = 200) -> List[Dict[str, Any]]:
    """ + '"""' + """Возвращает список слов и их частот.""" + '"""' + """
    c = Counter(tokens)
    return [{'word': w, 'count': n} for w, n in c.most_common(top_n)]

# ------------------ API PyWebView ------------------

class Api:
    def __init__(self):
        self.supported_extensions = get_supported_extensions()
        self.dependencies = check_dependencies()
    
    def analyze(self, payload: str) -> str:
        """ + '"""' + """
        payload: JSON-строка {
            text: optional str,
            url: optional str,
            lang: optional str (ru/en/kk/uz),
            top_n: optional int,
            file_content: optional str (base64 encoded),
            filename: optional str,
            use_ocr: optional bool
        }
        Возвращает JSON-строку с результатами или ошибкой.
        """ + '"""' + """
        try:
            data = json.loads(payload)
        except Exception as e:
            return json.dumps({'error': f'Неверный формат данных: {e}'})
        
        text = data.get('text')
        url = data.get('url')
        lang = (data.get('lang') or DEFAULT_LANG).lower()
        top_n = int(data.get('top_n') or 200)
        file_content = data.get('file_content')
        filename = data.get('filename')
        use_ocr = data.get('use_ocr', False)

        try:
            # Приоритет: файл > текст > URL
            if file_content and filename:
                import base64
                
                # Извлекаем base64 данные
                if ',' in file_content:
                    header, data_part = file_content.split(',', 1)
                else:
                    data_part = file_content
                
                try:
                    # Декодируем base64
                    file_bytes = base64.b64decode(data_part)
                except base64.binascii.Error as e:
                    return json.dumps({'error': f'Ошибка декодирования файла: {str(e)}'})
                
                # Проверяем размер файла
                if len(file_bytes) < 100:
                    return json.dumps({'error': f'Файл слишком маленький ({len(file_bytes)} байт).'})
                if len(file_bytes) > 100 * 1024 * 1024:  # 100MB для OCR
                    return json.dumps({'error': f'Файл слишком большой ({len(file_bytes)/1024/1024:.1f} МБ). Максимум 100 МБ.'})
                
                # Получаем правильное расширение
                file_ext = os.path.splitext(filename)[1]
                if not file_ext:
                    if filename.lower().endswith('.pdf'):
                        file_ext = '.pdf'
                    else:
                        file_ext = '.txt'
                
                # Создаем временный файл
                with tempfile.NamedTemporaryFile(
                    mode='wb', 
                    delete=False, 
                    suffix=file_ext,
                    prefix='upload_'
                ) as tmp:
                    tmp.write(file_bytes)
                    temp_path = tmp.name
                
                try:
                    # Парсим документ с опцией OCR
                    extracted_text, parsed_filename, error = parse_document(temp_path, use_ocr=use_ocr)
                    
                    if error:
                        # Для сканированных PDF даем дополнительную информацию
                        if "сканированный" in error.lower() and filename.lower().endswith('.pdf'):
                            if not use_ocr and self.dependencies.get('ocr_available'):
                                error += " Включите опцию OCR для сканированных PDF."
                        
                        # Добавляем информацию о размере
                        file_size_mb = len(file_bytes) / 1024 / 1024
                        error += f" | Размер: {file_size_mb:.1f} МБ"
                        
                        return json.dumps({'error': error})
                    
                    if not extracted_text or len(extracted_text.strip()) < 10:
                        return json.dumps({
                            'error': f'Не удалось извлечь текст из файла {parsed_filename}.'
                        })
                    
                    text = extracted_text
                    file_info = {
                        'filename': parsed_filename,
                        'chars_extracted': len(extracted_text),
                        'file_size': len(file_bytes),
                        'ocr_used': use_ocr
                    }
                    
                finally:
                    # Удаляем временный файл
                    try:
                        os.unlink(temp_path)
                    except:
                        pass
            
            elif url and not text:
                text = fetch_text_from_url(url)
                file_info = None
            elif text:
                file_info = None
            else:
                return json.dumps({'error': 'Не указан текст, URL или файл для анализа'})
            
            if not text or not text.strip():
                return json.dumps({'error': 'Не удалось получить текст для анализа'})
            
            # Анализируем текст
            tokens = normalize_and_tokenize(text)
            filtered = filter_stopwords(tokens, lang)
            top = get_top_frequencies(filtered, top_n=top_n)
            
            result = {
                'ok': True,
                'lang': lang,
                'total_tokens': len(tokens),
                'filtered_tokens': len(filtered),
                'top': top,
                'characters': len(text),
                'unique_words': len(set(filtered))
            }
            
            # Добавляем информацию о файле если был загружен файл
            if file_info:
                result['file_info'] = file_info
            
            return json.dumps(result)
            
        except requests.RequestException as rexc:
            return json.dumps({'error': 'Ошибка сети: ' + str(rexc)})
        except Exception as exc:
            return json.dumps({'error': 'Ошибка сервера: ' + str(exc)})
    
    def get_supported_formats(self) -> str:
        """ + '"""' + """Возвращает список поддерживаемых форматов файлов""" + '"""' + """
        return json.dumps({
            'extensions': self.supported_extensions,
            'dependencies': self.dependencies
        })

# ------------------ Старт приложения ------------------

def start_app():
    api = Api()
    window = webview.create_window(
        'WordFreq — анализатор частот слов (OCR поддержка)',
        'web/index.html',
        js_api=api,
        width=1100,
        height=800,
        resizable=True,
        # min_size=(900, 600)
    )
    webview.start(debug=False)

if __name__ == '__main__':
    start_app()""",
    "pdf_ocr.py": """""" + '"""' + """
OCR модуль для сканированных PDF (опциональная функция)
Использует Tesseract OCR для распознавания текста с изображений
""" + '"""' + """

import os
import tempfile
import subprocess
from typing import Optional, Tuple
import warnings

# Подавляем предупреждения PIL
warnings.filterwarnings("ignore", category=UserWarning)

def is_ocr_available() -> Tuple[bool, str]:
    """ + '"""' + """
    Проверяет доступность OCR компонентов
    Возвращает: (доступен_ли, сообщение)
    """ + '"""' + """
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
    """ + '"""' + """
    Извлекает текст из сканированного PDF через OCR
    Возвращает: (текст, сообщение)
    """ + '"""' + """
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
    """ + '"""' + """
    Определяет, является ли PDF сканированным
    threshold: минимальная доля текста на странице
    """ + '"""' + """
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
        return False, "Не удалось определить тип PDF"""",
    "web/app.js": """let currentFile = null;
let activeTab = 'text';

document.addEventListener('DOMContentLoaded', function() {
    initTabs();
    initFileUpload();
    initEventListeners();
});

function initTabs() {
    document.querySelectorAll('.tab').forEach(tab => {
        tab.addEventListener('click', function() {
            const tabId = this.getAttribute('data-tab');
            switchTab(tabId);
        });
    });
}

function switchTab(tabId) {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
    
    document.querySelector(`.tab[data-tab="${tabId}"]`).classList.add('active');
    document.getElementById(`${tabId}-tab`).classList.add('active');
    activeTab = tabId;
    
    // Показываем/скрываем опцию OCR
    const ocrOption = document.getElementById('ocr-option');
    if (tabId === 'file') {
        ocrOption.style.display = 'block';
    } else {
        ocrOption.style.display = 'none';
        if (currentFile) {
            clearFile();
        }
    }
}

function initFileUpload() {
    const fileInput = document.getElementById('file-input');
    const dropArea = document.getElementById('file-drop-area');
    const fileInfo = document.getElementById('file-info');
    
    dropArea.addEventListener('click', () => fileInput.click());
    
    dropArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropArea.style.background = '#e7f1ff';
    });
    
    dropArea.addEventListener('dragleave', () => {
        dropArea.style.background = '#f8f9fa';
    });
    
    dropArea.addEventListener('drop', (e) => {
        e.preventDefault();
        dropArea.style.background = '#f8f9fa';
        
        if (e.dataTransfer.files.length) {
            handleFileSelect(e.dataTransfer.files[0]);
        }
    });
    
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length) {
            handleFileSelect(e.target.files[0]);
        }
    });
    
    document.getElementById('remove-file-btn').addEventListener('click', clearFile);
}

function handleFileSelect(file) {
    const fileName = file.name.toLowerCase();
    const validExtensions = ['.txt', '.md', '.html', '.htm', '.pdf', '.docx', '.doc', '.csv', '.rtf'];
    const hasValidExtension = validExtensions.some(ext => fileName.endsWith(ext));
    
    if (!hasValidExtension) {
        alert('Неподдерживаемый формат файла. Разрешены: ' + validExtensions.join(', '));
        return;
    }
    
    const maxSize = 100 * 1024 * 1024;
    if (file.size > maxSize) {
        alert(`Файл слишком большой (${formatFileSize(file.size)}). Максимум: ${formatFileSize(maxSize)}`);
        return;
    }
    
    if (file.size < 100) {
        alert('Файл слишком маленький (<100 байт). Возможно поврежден.');
        return;
    }
    
    currentFile = file;
    updateFileInfo();
    switchTab('file');
    setStatus(`✅ Файл "${file.name}" готов к анализу (${formatFileSize(file.size)})`, 'success');
}

function updateFileInfo() {
    if (!currentFile) return;
    
    const fileInfo = document.getElementById('file-info');
    const fileName = document.getElementById('file-name');
    const fileSize = document.getElementById('file-size');
    
    fileName.textContent = currentFile.name;
    fileSize.textContent = `Размер: ${formatFileSize(currentFile.size)}`;
    fileInfo.style.display = 'block';
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Б';
    const k = 1024;
    const sizes = ['Б', 'КБ', 'МБ', 'ГБ'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function clearFile() {
    currentFile = null;
    document.getElementById('file-input').value = '';
    document.getElementById('file-info').style.display = 'none';
    document.getElementById('file-summary').style.display = 'none';
    document.getElementById('use-ocr').checked = false;
}

function initEventListeners() {
    document.getElementById('analyze-btn').addEventListener('click', analyze);
    document.getElementById('clear-btn').addEventListener('click', clearAll);
    document.getElementById('check-deps-btn').addEventListener('click', checkDependencies);
    
    document.getElementById('text-input').addEventListener('keydown', function(e) {
        if (e.ctrlKey && e.key === 'Enter') {
            analyze();
        }
    });
}

async function checkDependencies() {
    setStatus('⏳ Проверяю зависимости...');
    try {
        const res = await window.pywebview.api.get_supported_formats();
        const data = JSON.parse(res);
        
        let message = '📦 ЗАВИСИМОСТИ ПРОГРАММЫ:\n\n';
        
        message += '📄 Основные библиотеки:\n';
        message += `  • pdfplumber: ${data.dependencies.pdfplumber ? '✅' : '❌'}\n`;
        message += `  • python-docx: ${data.dependencies.docx ? '✅' : '❌'}\n`;
        message += `  • striprtf: ${data.dependencies.striprtf ? '✅' : '❌'}\n`;
        
        message += '\n🔍 OCR возможности:\n';
        message += `  • OCR доступен: ${data.dependencies.ocr_available ? '✅' : '❌'}\n`;
        if (data.dependencies.ocr_available) {
            message += `  • Сообщение: ${data.dependencies.ocr_message}\n`;
        }
        
        message += '\n📁 Поддерживаемые форматы:\n';
        data.extensions.forEach(ext => {
            message += `  • ${ext}\n`;
        });
        
        alert(message);
        setStatus('✅ Проверка зависимостей завершена');
    } catch (e) {
        console.error('Error checking dependencies:', e);
        setStatus('❌ Ошибка при проверке зависимостей', 'error');
    }
}

async function analyze() {
    const lang = document.getElementById('lang-input').value;
    const topN = parseInt(document.getElementById('top-n-input').value) || 200;
    const useOcr = document.getElementById('use-ocr').checked;
    
    let payload = { 
        lang: lang, 
        top_n: topN,
        use_ocr: useOcr
    };
    
    if (activeTab === 'text') {
        const text = document.getElementById('text-input').value.trim();
        if (!text) {
            setStatus('❌ Введите текст для анализа', 'error');
            return;
        }
        if (text.length < 10) {
            setStatus('❌ Текст слишком короткий (<10 символов)', 'error');
            return;
        }
        payload.text = text;
        
    } else if (activeTab === 'url') {
        const url = document.getElementById('url-input').value.trim();
        if (!url) {
            setStatus('❌ Введите URL для анализа', 'error');
            return;
        }
        if (!url.startsWith('http://') && !url.startsWith('https://')) {
            setStatus('❌ URL должен начинаться с http:// или https://', 'error');
            return;
        }
        payload.url = url;
        
    } else if (activeTab === 'file') {
        if (!currentFile) {
            setStatus('❌ Выберите файл для анализа', 'error');
            return;
        }
        
        const reader = new FileReader();
        reader.onload = async function(e) {
            payload.file_content = e.target.result;
            payload.filename = currentFile.name;
            
            await performAnalysis(payload);
        };
        reader.onerror = function() {
            setStatus('❌ Ошибка при чтении файла', 'error');
        };
        reader.readAsDataURL(currentFile);
        return;
    }
    
    await performAnalysis(payload);
}

async function performAnalysis(payload) {
    setStatus('⏳ Анализирую...', 'info');
    document.getElementById('results-list').innerHTML = '<li>⏳ Обработка...</li>';
    
    try {
        const res = await window.pywebview.api.analyze(JSON.stringify(payload));
        const data = JSON.parse(res);
        
        if (data.error) {
            setStatus('❌ ' + data.error, 'error');
            renderResults(null);
            return;
        }
        
        let statusMsg = `✅ Проанализировано: ${data.total_tokens} слов, после фильтрации: ${data.filtered_tokens}`;
        if (data.unique_words) {
            statusMsg += `, уникальных: ${data.unique_words}`;
        }
        
        if (data.file_info) {
            statusMsg += ` | Файл: ${data.file_info.filename}`;
            if (data.file_info.file_size) {
                statusMsg += ` (${formatFileSize(data.file_info.file_size)})`;
            }
            statusMsg += ` | Символов: ${data.file_info.chars_extracted}`;
            if (data.file_info.ocr_used) {
                statusMsg += ' | 🔍 OCR использован';
            }
            showFileSummary(data.file_info);
        }
        
        if (data.characters) {
            statusMsg += ` | Всего символов: ${data.characters}`;
        }
        
        setStatus(statusMsg, 'success');
        renderResults(data.top);
        
    } catch (e) {
        console.error('Analysis error:', e);
        setStatus('❌ Ошибка: ' + e.toString(), 'error');
        renderResults(null);
    }
}

function showFileSummary(fileInfo) {
    const fileSummary = document.getElementById('file-summary');
    let html = `<div class="file-summary-card">
        <strong>📄 ${fileInfo.filename}</strong><br>
        Размер: ${formatFileSize(fileInfo.file_size || 0)}`;
    
    if (fileInfo.ocr_used) {
        html += '<br>🔍 Использован OCR для распознавания';
    }
    
    html += `<br>Извлечено символов: ${fileInfo.chars_extracted}
        </div>`;
    
    fileSummary.innerHTML = html;
    fileSummary.style.display = 'block';
}

function renderResults(list) {
    const container = document.getElementById('results-list');
    container.innerHTML = '';
    
    if (!list || !list.length) {
        container.innerHTML = '<li>Нет результатов для отображения</li>';
        return;
    }
    
    const maxCount = list[0].count;
    let totalWords = 0;
    
    list.forEach((item, index) => {
        const li = document.createElement('li');
        
        const percentage = Math.min(100, Math.round((item.count / maxCount) * 100));
        
        let color, bgColor;
        if (index < 10) {
            color = '#dc2626';
            bgColor = '#fef2f2';
        } else if (index < 30) {
            color = '#ea580c';
            bgColor = '#fff7ed';
        } else if (index < 50) {
            color = '#ca8a04';
            bgColor = '#fefce8';
        } else if (index < 100) {
            color = '#16a34a';
            bgColor = '#f0fdf4';
        } else {
            color = '#2563eb';
            bgColor = '#eff6ff';
        }
        
        li.innerHTML = `
            <span class="word" style="font-weight: bold; color: ${color};">
                ${index + 1}. ${item.word}
            </span>
            <span class="count" style="color: #666; margin-left: 10px; background: ${bgColor}; padding: 2px 8px; border-radius: 12px;">
                ${item.count} (${percentage}%)
            </span>
        `;
        container.appendChild(li);
        totalWords += item.count;
    });
    
    const summaryLi = document.createElement('li');
    summaryLi.innerHTML = `<hr style="margin: 10px 0; border-color: #eee;">
        <div style="color: #6b7280; font-size: 0.9em;">
            Всего слов в топе: ${totalWords} | Показано: ${list.length} слов
        </div>`;
    container.appendChild(summaryLi);
}

function setStatus(text, type = 'info') {
    const summary = document.getElementById('summary');
    summary.textContent = text;
    
    switch(type) {
        case 'error':
            summary.style.color = '#dc2626';
            summary.style.background = '#fef2f2';
            summary.style.borderLeft = '4px solid #dc2626';
            break;
        case 'success':
            summary.style.color = '#16a34a';
            summary.style.background = '#f0fdf4';
            summary.style.borderLeft = '4px solid #16a34a';
            break;
        case 'info':
            summary.style.color = '#2563eb';
            summary.style.background = '#eff6ff';
            summary.style.borderLeft = '4px solid #2563eb';
            break;
        default:
            summary.style.color = '#111';
            summary.style.background = '#f8fafc';
            summary.style.borderLeft = '4px solid #e5e7eb';
    }
}

function clearAll() {
    document.getElementById('text-input').value = '';
    document.getElementById('url-input').value = '';
    document.getElementById('results-list').innerHTML = '';
    document.getElementById('file-summary').style.display = 'none';
    clearFile();
    setStatus('Готов к анализу. Введите текст, URL или загрузите файл.', 'info');
    switchTab('text');
}""",
    "web/index.html": """<!doctype html>
<html lang="ru">
<head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>WordFreq — анализатор с OCR</title>
    <link rel="stylesheet" href="./style.css" />
    <style>
        .file-drop-area {
            border: 2px dashed #0366d6;
            border-radius: 8px;
            padding: 40px 20px;
            text-align: center;
            margin: 10px 0;
            background: #f8f9fa;
            cursor: pointer;
            transition: all 0.3s;
        }
        .file-drop-area:hover {
            background: #e7f1ff;
            border-color: #024ea1;
        }
        .ocr-option {
            margin: 15px 0;
            padding: 15px;
            background: #f0f9ff;
            border-radius: 8px;
            border: 1px solid #bae6fd;
            display: none;
        }
        .ocr-info {
            font-size: 0.9em;
            color: #475569;
            margin-top: 5px;
        }
        .tab-container {
            display: flex;
            border-bottom: 1px solid #ddd;
            margin-bottom: 20px;
        }
        .tab {
            padding: 12px 24px;
            cursor: pointer;
            border: none;
            background: #f1f5f9;
            margin-right: 5px;
            border-radius: 6px 6px 0 0;
        }
        .tab.active {
            background: #3b82f6;
            color: white;
        }
        .tab-content {
            display: none;
            animation: fadeIn 0.3s;
        }
        .tab-content.active {
            display: block;
        }
        @keyframes fadeIn {
            from { opacity: 0; }
            to { opacity: 1; }
        }
        .warning-box {
            background: #fef3c7;
            border: 1px solid #f59e0b;
            color: #92400e;
            padding: 10px;
            border-radius: 6px;
            margin: 10px 0;
            font-size: 0.9em;
        }
    </style>
</head>
<body>
    <main class="container">
        <h1>WordFreq — анализатор частот слов</h1>
        <p class="description">Анализируйте текст из текста, URL или документов (PDF, DOCX, TXT, HTML, CSV, RTF, DOC)</p>

        <div class="tab-container">
            <div class="tab active" data-tab="text">📝 Текст</div>
            <div class="tab" data-tab="url">🌐 URL</div>
            <div class="tab" data-tab="file">📁 Файл</div>
        </div>

        <div class="controls">
            <!-- Вкладка: Текст -->
            <div id="text-tab" class="tab-content active">
                <label>Вставьте текст для анализа</label>
                <textarea id="text-input" placeholder="Вставьте текст сюда... Можно использовать Ctrl+Enter для быстрого анализа"></textarea>
                <p class="hint">Ctrl+Enter — быстрый анализ</p>
            </div>

            <!-- Вкладка: URL -->
            <div id="url-tab" class="tab-content">
                <label>URL веб-страницы</label>
                <input id="url-input" type="url" placeholder="https://example.com/article" />
                <p class="hint">Поддерживаются HTML-страницы. Динамический контент может не извлекаться.</p>
            </div>

            <!-- Вкладка: Файл -->
            <div id="file-tab" class="tab-content">
                <label>Загрузите документ</label>
                <div class="file-drop-area" id="file-drop-area">
                    <p style="font-size: 1.2em; margin-bottom: 10px;">📎 Перетащите файл сюда</p>
                    <p style="margin-bottom: 5px;">или кликните для выбора файла</p>
                    <p class="ocr-info">
                        Поддерживаемые форматы: .txt, .md, .html, .pdf, .docx, .csv, .doc, .rtf<br>
                        Максимальный размер: 100 МБ
                    </p>
                    <input type="file" id="file-input" class="file-input" accept=".txt,.md,.html,.htm,.pdf,.docx,.doc,.csv,.rtf">
                </div>
                
                <div id="file-info" class="file-info" style="display: none;">
                    <div class="file-name" id="file-name"></div>
                    <div class="file-size" id="file-size"></div>
                    <button id="remove-file-btn" style="margin-top: 10px; background: #dc3545;">Удалить файл</button>
                </div>
                
                <!-- Опция OCR -->
                <div class="ocr-option" id="ocr-option">
                    <label>
                        <input type="checkbox" id="use-ocr"> Использовать OCR для сканированных PDF
                    </label>
                    <p class="ocr-info">Внимание: OCR работает медленно. Включайте только для сканированных документов.</p>
                </div>
                
                <div class="warning-box">
                    ⚠️ <strong>Внимание:</strong> 
                    <ul style="margin: 5px 0; padding-left: 20px;">
                        <li>Для .doc файлов требуется установленный antiword</li>
                        <li>Сканированные PDF (изображения) требуют OCR</li>
                        <li>Защищенные/зашифрованные PDF не поддерживаются</li>
                    </ul>
                </div>
            </div>

            <!-- Общие настройки -->
            <div class="settings">
                <label>Язык для фильтрации стоп-слов</label>
                <select id="lang-input">
                    <option value="ru">Русский</option>
                    <option value="en">English</option>
                    <option value="kk">Қазақша</option>
                    <option value="uz">O'zbekcha</option>
                </select>

                <label>Количество слов в топе</label>
                <input id="top-n-input" type="number" value="200" min="10" max="1000" style="width: 120px;">
            </div>

            <div class="row">
                <button id="analyze-btn">🔍 Анализировать</button>
                <button id="clear-btn">🗑️ Очистить всё</button>
            </div>
        </div>

        <section class="results">
            <h2>📊 Результаты анализа</h2>
            <div id="summary" class="summary">Готов к анализу. Введите текст, URL или загрузите файл.</div>
            <div id="file-summary" class="file-summary" style="display: none;"></div>
            <ol id="results-list"></ol>
        </section>

        <div class="footer">
            <p>
                WordFreq v2.0 • 
                <a href="#" id="check-deps-btn">Проверить зависимости</a> • 
                Макс. размер файла: 100 МБ
            </p>
            <p class="ocr-info">
                📁 Поддерживаемые форматы: TXT, MD, HTML, PDF, DOCX, DOC, CSV, RTF • 
                🔍 OCR для сканированных PDF
            </p>
        </div>
    </main>

    <script src="./app.js"></script>
</body>
</html>""",
    "web/style.css": """:root {
    font-family: Inter, system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial;
    line-height: 1.6;
}

body {
    margin: 0;
    padding: 20px;
    background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
    color: #111;
    min-height: 100vh;
}

.container {
    max-width: 1000px;
    margin: 0 auto;
    background: white;
    border-radius: 12px;
    padding: 30px;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.1);
}

h1 {
    margin: 0 0 10px;
    color: #1e40af;
    font-size: 2.2em;
}

.description {
    color: #6b7280;
    margin-bottom: 25px;
    font-size: 1.1em;
}

.controls {
    background: #f8fafc;
    padding: 25px;
    border-radius: 10px;
    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
    margin-bottom: 25px;
    border: 1px solid #e2e8f0;
}

label {
    display: block;
    margin: 15px 0 8px;
    font-weight: 600;
    color: #374151;
}

textarea {
    width: 100%;
    height: 160px;
    padding: 12px;
    border-radius: 8px;
    border: 2px solid #e5e7eb;
    resize: vertical;
    font-family: inherit;
    font-size: 1em;
    transition: border-color 0.3s;
    background: white;
}

textarea:focus, input:focus, select:focus {
    outline: none;
    border-color: #3b82f6;
    box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}

input[type=url], input[type=text], input[type=number], select {
    width: 100%;
    padding: 10px 12px;
    border-radius: 8px;
    border: 2px solid #e5e7eb;
    font-family: inherit;
    font-size: 1em;
    background: white;
}

.hint {
    margin-top: 5px;
    font-size: 0.9em;
    color: #6b7280;
    font-style: italic;
}

.settings {
    margin: 20px 0;
    padding: 20px;
    background: #f0f9ff;
    border-radius: 8px;
    border: 1px dashed #60a5fa;
}

.row {
    display: flex;
    gap: 12px;
    margin-top: 20px;
}

button {
    padding: 12px 24px;
    border-radius: 8px;
    border: 0;
    background: linear-gradient(to right, #3b82f6, #1d4ed8);
    color: white;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.3s;
    font-size: 1em;
    flex: 1;
}

button:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(59, 130, 246, 0.3);
}

button:active {
    transform: translateY(0);
}

button#clear-btn {
    background: linear-gradient(to right, #6b7280, #4b5563);
}

button#clear-btn:hover {
    box-shadow: 0 4px 12px rgba(107, 114, 128, 0.3);
}

.results {
    margin-top: 30px;
    background: white;
    padding: 20px;
    border-radius: 10px;
    border: 2px solid #e5e7eb;
}

.results h2 {
    margin-top: 0;
    color: #1e40af;
    border-bottom: 2px solid #e5e7eb;
    padding-bottom: 10px;
}

.summary {
    margin: 15px 0;
    padding: 12px;
    background: #f0f9ff;
    border-radius: 8px;
    font-weight: 500;
    border-left: 4px solid #3b82f6;
}

#results-list {
    padding-left: 20px;
    margin-top: 20px;
    max-height: 500px;
    overflow-y: auto;
}

#results-list li {
    padding: 8px 0;
    border-bottom: 1px solid #f3f4f6;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

#results-list li:last-child {
    border-bottom: none;
}

.word {
    font-size: 1.1em;
}

.count {
    font-family: 'Courier New', monospace;
    background: #f8fafc;
    padding: 4px 8px;
    border-radius: 6px;
    font-weight: bold;
}

.footer {
    margin-top: 30px;
    padding-top: 20px;
    border-top: 1px solid #e5e7eb;
    text-align: center;
    color: #6b7280;
    font-size: 0.9em;
}

.footer a {
    color: #3b82f6;
    text-decoration: none;
    font-weight: 500;
}

.footer a:hover {
    text-decoration: underline;
}



/* Чтение документов */
.file-drop-area {
    border: 2px dashed #0366d6;
    border-radius: 8px;
    padding: 40px 20px;
    text-align: center;
    margin: 10px 0;
    background: #f8f9fa;
    cursor: pointer;
    transition: all 0.3s;
}
.file-drop-area:hover {
    background: #e7f1ff;
    border-color: #024ea1;
}
.file-drop-area.active {
    background: #d1e7ff;
    border-color: #024ea1;
}
.file-input {
    display: none;
}
.file-info {
    margin: 10px 0;
    padding: 10px;
    background: #e9ecef;
    border-radius: 6px;
    display: none;
}
.file-info.show {
    display: block;
}
.file-name {
    font-weight: bold;
    color: #0366d6;
}
.file-size {
    color: #6c757d;
    font-size: 0.9em;
}
.supported-formats {
    margin-top: 5px;
    font-size: 0.85em;
    color: #6c757d;
}
.tab-container {
    display: flex;
    border-bottom: 1px solid #ddd;
    margin-bottom: 15px;
}
.tab {
    padding: 10px 20px;
    cursor: pointer;
    border: 1px solid transparent;
    border-bottom: none;
    background: #f8f9fa;
    margin-right: 5px;
    border-radius: 6px 6px 0 0;
}
.tab.active {
    background: #fff;
    border-color: #ddd #ddd #fff #ddd;
    font-weight: bold;
}
.tab-content {
    display: none;
}
.tab-content.active {
    display: block;
}



/* Адаптивность */
@media (max-width: 768px) {
    body {
        padding: 10px;
    }
    
    .container {
        padding: 20px;
    }
    
    .row {
        flex-direction: column;
    }
    
    button {
        width: 100%;
    }
}""",
}
