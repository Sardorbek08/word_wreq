import json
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
# Импортируем стоп-слова из отдельного файла
from stopwords import get_stopwords

# ------------------ Стоп-слова (служебные слова) ------------------
# Используем объединенный набор стоп-слов из файла stopwords.py
STOPWORDS_SET = get_stopwords()

# ------------------ Утилиты ------------------

def fetch_text_from_url(url: str, timeout: int = 15) -> str:
    """
    Скачиваем страницу и извлекаем текст.
    Если текст слишком короткий, выводим подсказку о динамическом контенте.
    """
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
    """Приведение текста к нижнему регистру и токенизация (Unicode-буквы)."""
    text = text.lower()
    text = re.sub(r"[\u00A0\u2000-\u200B]+", ' ', text)
    text = re.sub(r'https?://\S+|www\.\S+|\S+@\S+', ' ', text)
    tokens = re.findall(r"[^\W\d_]+", text, flags=re.UNICODE)
    return tokens

def filter_stopwords_and_single_chars(tokens: List[str]) -> List[str]:
    """
    Фильтрация:
    1. Служебных слов (стоп-слов)
    2. Однобуквенных слов
    """
    # Удаляем однобуквенные слова (кроме 'я' и других исключений при необходимости)
    filtered_tokens = [t for t in tokens if len(t) > 1]
    
    # Удаляем стоп-слова
    filtered_tokens = [t for t in filtered_tokens if t not in STOPWORDS_SET]
    
    return filtered_tokens

def get_top_frequencies(tokens: List[str], top_n: int = 200) -> List[Dict[str, Any]]:
    """Возвращает список слов и их частот."""
    c = Counter(tokens)
    return [{'word': w, 'count': n} for w, n in c.most_common(top_n)]

# ------------------ API PyWebView ------------------

class Api:
    def __init__(self):
        self.supported_extensions = get_supported_extensions()
        self.dependencies = check_dependencies()
    
    def analyze(self, payload: str) -> str:
        """
        payload: JSON-строка {
            text: optional str,
            url: optional str,
            top_n: optional int,
            file_content: optional str (base64 encoded),
            filename: optional str,
            use_ocr: optional bool
        }
        Возвращает JSON-строку с результатами или ошибкой.
        """
        try:
            data = json.loads(payload)
        except Exception as e:
            return json.dumps({'error': f'Неверный формат данных: {e}'})
        
        text = data.get('text')
        url = data.get('url')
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
            filtered = filter_stopwords_and_single_chars(tokens)
            top = get_top_frequencies(filtered, top_n=top_n)
            
            result = {
                'ok': True,
                'total_tokens': len(tokens),
                'filtered_tokens': len(filtered),
                'top': top,
                'characters': len(text),
                'unique_words': len(set(filtered)),
                'single_chars_removed': len(tokens) - len([t for t in tokens if len(t) > 1]),
                'stopwords_removed': len([t for t in tokens if len(t) > 1]) - len(filtered)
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
        """Возвращает список поддерживаемых форматов файлов"""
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
    )
    webview.start(debug=False)

if __name__ == '__main__':
    start_app()