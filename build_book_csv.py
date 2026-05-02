"""
build_book_csv.py
Собирает CSV и Excel файл с данными о печатных книгах (метаданные + извлечённый текст).
Для каждой книги в папке mybooks/book читает JSON (метаданные) и TXT (текст),
формирует запись с полями: id, title, author, author_gender, year, language, publisher,
age_marker, pages, is_translation, translator, narrator, description, text, type.
"""

import os
import json
import pandas as pd

# ==============================
# КОНФИГУРАЦИЯ
# ==============================
BOOKS_DIR = "mybooks/book"                # папка с книгами (подпапки)

# Ручное указание пола авторов (если не удаётся определить автоматически)
AUTHOR_GENDER_MANUAL = {
    "Элджернон Генри Блэквуд": "м",
    "Эдгар Аллан По": "м",
    "Роберт Льюис Стивенсон": "м",
    "Мэри Шелли": "ж"
}

# Ручное указание года публикации (JSON часто не содержит или содержит странные значения)
YEAR_CORRECT = {
    "Вендиго": 2023,
    "Падение дома Эшер": "",      # оставляем пустым
    "Странная история доктора Джекила и мистера Хайда": 2022,
    "Франкенштейн, или Современный Прометей": "",
}

DEFAULT_LANGUAGE = "ru"

# ==============================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ==============================

def clean_text(text):
    """Удаляет лишние пробелы и переносы строк."""
    if not isinstance(text, str):
        return ""
    return ' '.join(text.split())

def get_first_publisher(publishers_list):
    """Из списка издательств возвращает название первого (или пустую строку)."""
    if publishers_list and isinstance(publishers_list, list):
        first = publishers_list[0]
        if isinstance(first, dict):
            return first.get('name', '')
    return ''

def get_translators_string(translators_list):
    """Из списка переводчиков формирует строку с именами через запятую."""
    if not translators_list or not isinstance(translators_list, list):
        return ''
    names = [t.get('name', '') for t in translators_list if isinstance(t, dict) and t.get('name')]
    return ', '.join(names)

# ==============================
# ОСНОВНАЯ ЛОГИКА
# ==============================

def process_books():
    """Обходит папки с книгами, собирает данные и возвращает список записей."""
    records = []
    if not os.path.exists(BOOKS_DIR):
        print(f"❌ Папка {BOOKS_DIR} не найдена")
        return records

    for book_folder in os.listdir(BOOKS_DIR):
        folder_path = os.path.join(BOOKS_DIR, book_folder)
        if not os.path.isdir(folder_path):
            continue

        # Ищем JSON и TXT файлы в папке
        json_file = None
        txt_file = None
        for f in os.listdir(folder_path):
            full = os.path.join(folder_path, f)
            if f.endswith('.json'):
                json_file = full
            elif f.endswith('.txt'):
                txt_file = full

        if not json_file or not txt_file:
            print(f"⚠️ Пропускаем {book_folder}: нет JSON или TXT")
            continue

        # Читаем метаданные
        try:
            with open(json_file, 'r', encoding='utf-8') as jf:
                data = json.load(jf)
                book_data = data.get('book', {})
        except Exception as e:
            print(f"❌ Ошибка чтения JSON в {book_folder}: {e}")
            continue

        title = book_data.get('title', book_folder)
        author = book_data.get('authors', '').strip()
        year = YEAR_CORRECT.get(title, '')
        language = book_data.get('language', DEFAULT_LANGUAGE)
        publisher = get_first_publisher(book_data.get('publishers', []))
        age_marker = book_data.get('age_restriction', '')
        pages = book_data.get('paper_pages', '')
        translator_str = get_translators_string(book_data.get('translators', []))
        # Аннотация: пробуем поле annotation, если пусто – editor_annotation
        description = book_data.get('annotation', '') or book_data.get('editor_annotation', '')
        description = ' '.join(description.split())

        # Читаем и очищаем текст книги
        try:
            with open(txt_file, 'r', encoding='utf-8') as tf:
                raw_text = tf.read()
                clean_text_content = clean_text(raw_text)
        except Exception as e:
            print(f"❌ Ошибка чтения TXT в {book_folder}: {e}")
            continue

        # Определяем пол автора (из ручного словаря или по умолчанию пусто)
        author_gender = AUTHOR_GENDER_MANUAL.get(author, '')

        # Все отобранные книги – переводные (оригиналы на английском)
        is_translation = True

        records.append({
            'id': len(records) + 1,
            'title': title,
            'author': author,
            'author_gender': author_gender,
            'year': year,
            'language': language,
            'publisher': publisher,
            'age_marker': age_marker,
            'pages': pages,
            'is_translation': is_translation,
            'translator': translator_str,
            'narrator': '',                     # у книг нет чтеца
            'description': description,
            'text': clean_text_content,
            'type': 'book'
        })
    return records


if __name__ == "__main__":
    records = process_books()
    if records:
        df = pd.DataFrame(records)
        df.to_excel("books.xlsx", index=False)
        df.to_csv("books.csv", index=False, encoding='utf-8-sig', quoting=1)  # quoting=1 для экранирования
        print(f"✅ Сохранено {len(records)} книг в books.csv и books.xlsx")
    else:
        print("❌ Не найдено книг с JSON и TXT")