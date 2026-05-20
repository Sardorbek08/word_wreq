let currentFile = null;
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
    const topN = parseInt(document.getElementById('top-n-input').value) || 200;
    const useOcr = document.getElementById('use-ocr').checked;
    
    let payload = { 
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
        
        let statusMsg = `✅ Проанализировано: ${data.total_tokens} слов`;
        statusMsg += ` | После фильтрации: ${data.filtered_tokens} слов`;
        
        if (data.unique_words) {
            statusMsg += ` | Уникальных: ${data.unique_words}`;
        }
        
        if (data.single_chars_removed !== undefined) {
            statusMsg += ` | Удалено однобуквенных: ${data.single_chars_removed}`;
        }
        
        if (data.stopwords_removed !== undefined) {
            statusMsg += ` | Удалено стоп-слов: ${data.stopwords_removed}`;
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
}