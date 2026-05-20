# generate_all_files.py
"""
Скрипт для автоматического создания all_files.py
- Сканирует все файлы проекта рекурсивно
- Кладёт их содержимое в словарь files с ключом = относительный путь
- Создаёт / обновляет all_files.py
"""

import os

# Путь к корню проекта (где лежат main.py, static/, ...)
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_FILE = "all_files.py"

IGNORE_DIRS = {'.git', '__pycache__', 'venv', "tesseract"}
IGNORE_FILES = {OUTPUT_FILE, "generate_all_files.py", "install_all.bat", "build_exe.py", "README.md", "requirements.txt"}

def read_file(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()

def escape_triple_quotes(s):
    # экранируем тройные кавычки
    s = s.replace('"""', '""" + \'"""\' + """')
    # удаляем нестандартные символы окончания строк LS (\u2028) и PS (\u2029)
    s = s.replace('\u2028', '').replace('\u2029', '')
    return s


def main():
    all_files = {}

    for root, dirs, files in os.walk(PROJECT_DIR):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        for file in files:
            if file in IGNORE_FILES:
                continue
            full_path = os.path.join(root, file)
            rel_path = os.path.relpath(full_path, PROJECT_DIR).replace("\\", "/")
            content = read_file(full_path)
            content = escape_triple_quotes(content)
            all_files[rel_path] = content

    # записываем all_files.py
    with open(os.path.join(PROJECT_DIR, OUTPUT_FILE), "w", encoding="utf-8") as f:
        f.write("# auto-generated file: all_files.py\n")
        f.write("files = {\n")
        for path, content in all_files.items():
            f.write(f'    "{path}": """{content}""",\n')
        f.write("}\n")

    print(f"Generated {OUTPUT_FILE} with {len(all_files)} files.")

if __name__ == "__main__":
    main()
