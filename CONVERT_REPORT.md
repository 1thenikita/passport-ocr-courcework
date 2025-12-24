# Инструкция по конвертации отчёта в DOCX

Файл `coursework_report.md` содержит полный текст курсовой работы в формате Markdown.

## Способы конвертации в DOCX:

### 1. Pandoc (рекомендуется)

```bash
# Установка pandoc (если не установлен)
# macOS:
brew install pandoc

# Linux:
sudo apt-get install pandoc

# Windows:
# Скачать с https://pandoc.org/installing.html

# Конвертация
pandoc coursework_report.md -o coursework_report.docx \
  --reference-doc=reference.docx  # опционально: шаблон стилей
```

### 2. Онлайн-конвертеры

- https://www.markdowntopdf.com/
- https://dillinger.io/ (экспорт в DOCX)
- https://www.markdowntoword.com/

### 3. Microsoft Word

1. Откройте Word
2. Файл → Открыть → выберите `coursework_report.md`
3. Word автоматически конвертирует Markdown
4. Сохраните как DOCX

### 4. Google Docs

1. Загрузите MD файл в Google Drive
2. Откройте через Google Docs
3. Скачайте как DOCX

## Форматирование для БГИТУ:

После конвертации проверьте:
- ✅ Титульный лист
- ✅ Нумерация страниц
- ✅ Оглавление (автоматическое)
- ✅ Размер шрифта: 14pt для основного текста
- ✅ Межстрочный интервал: 1.5
- ✅ Поля: 2.5 см со всех сторон
- ✅ Список литературы в правильном формате

## Примечание:

Если нужен готовый DOCX файл с правильным форматированием, можно использовать шаблон БГИТУ и скопировать содержимое из MD файла.


