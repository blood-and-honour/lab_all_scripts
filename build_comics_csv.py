"""
build_comics_csv.py
Собирает CSV и Excel файл с данными о комиксах (метаданные + распознанный текст).
Для каждого комикса в папке mybooks/comicbook читает JSON (метаданные) и TXT (текст после OCR),
исправляет переносы слов (например, "са- мый" -> "самый") и формирует запись.
"""

import os
import json
import re
import csv
import pandas as pd
from datetime import datetime

# ==============================
# КОНФИГУРАЦИЯ
# ==============================
COMICS_DIR = "mybooks/comicbook"                    # папка с комиксами
DEFAULT_LANGUAGE = "ru"
AUTHOR_GENDER_DEFAULT = "м"                         # пол автора по умолчанию (все мужчины)
# Ручные переводчики (если отсутствуют в JSON)
MANUAL_TRANSLATORS = {
    "Дагон с иллюстрациями Армеля Гольма": "Юрий Соколов, Марина Тютина",
}
# Список иностранных авторов (по ним определяется переводность)
FOREIGN_AUTHORS = {'лавкрафт', 'по', 'райтсон', 'корбен', 'lovecraft', 'poe', 'wrightson'}

# ==============================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ==============================

def fix_hyphenation(text):
    """
    Склеивает слова, разбитые переносом с дефисом и пробелом.
    Пример: "Оставший- ся" -> "Оставшийся"
    Поддерживает разные виды дефисов (короткое, длинное тире) и пробелов.
    """
    # Заменяем все виды пробелов (включая неразрывные) на обычный пробел
    text = re.sub(r'[\s\u00A0]+', ' ', text)
    # Заменяем все виды дефисов/тире на обычный дефис
    text = re.sub(r'[–—]', '-', text)
    # Паттерн: слово, дефис, пробел, слово → склеиваем
    pattern = re.compile(r'(\b\w+)\s*-\s*(\w+\b)')
    prev = None
    while prev != text:
        prev = text
        text = pattern.sub(r'\1\2', text)
    return text

def basic_clean_text(text):
    """Минимальная очистка: удаление лишних пробелов и объединение строк."""
    if not isinstance(text, str):
        return ""
    text = text.replace('\n', ' ').replace('\r', ' ')
    return ' '.join(text.split())

def get_comic_year(comic_data):
    """
    Извлекает год из метаданных комикса.
    Пробует поле original_year, затем publication_date (timestamp).
    """
    year = comic_data.get('original_year')
    if year and isinstance(year, int) and 1800 < year < 2026:
        return str(year)
    pub_date = comic_data.get('publication_date')
    if pub_date and isinstance(pub_date, (int, float)):
        try:
            return str(datetime.fromtimestamp(pub_date).year)
        except Exception:
            pass
    return ''

def get_authors(authors_list):
    """Из списка авторов возвращает строку с именами через запятую."""
    if not authors_list or not isinstance(authors_list, list):
        return ''
    names = [a.get('name', '') for a in authors_list if isinstance(a, dict) and a.get('name')]
    return ', '.join(names)

def get_publisher(publishers_list):
    """Возвращает название первого издательства из списка (или пустую строку)."""
    if not publishers_list or not isinstance(publishers_list, list):
        return ''
    for p in publishers_list:
        if isinstance(p, dict) and p.get('name'):
            return p['name']
    return ''

def get_translators(translators_list, title):
    """
    Возвращает переводчиков: из JSON или из ручного словаря MANUAL_TRANSLATORS.
    """
    if translators_list and isinstance(translators_list, list):
        names = [t.get('name', '') for t in translators_list if isinstance(t, dict) and t.get('name')]
        if names:
            return ', '.join(names)
    if title in MANUAL_TRANSLATORS:
        return MANUAL_TRANSLATORS[title]
    return ''

# ==============================
# ОСНОВНАЯ ЛОГИКА
# ==============================

def process_comics(comics_dir=COMICS_DIR):
    """Обходит папки с комиксами, собирает данные и возвращает список записей."""
    records = []
    if not os.path.exists(comics_dir):
        print(f"❌ Папка {comics_dir} не найдена")
        return records

    for comic_folder in os.listdir(comics_dir):
        folder_path = os.path.join(comics_dir, comic_folder)
        if not os.path.isdir(folder_path):
            continue

        # Ищем TXT и JSON файлы в папке комикса
        txt_file = None
        json_file = None
        for f in os.listdir(folder_path):
            if f.lower().endswith('.txt'):
                txt_file = os.path.join(folder_path, f)
            elif f.endswith('.json'):
                json_file = os.path.join(folder_path, f)

        if not txt_file:
            print(f"⚠️ Пропускаем {comic_folder}: нет TXT-файла")
            continue

        # Читаем и обрабатываем текст
        try:
            with open(txt_file, 'r', encoding='utf-8') as f:
                raw_text = f.read()
        except Exception as e:
            print(f"❌ Ошибка чтения TXT в {comic_folder}: {e}")
            continue

        raw_text = fix_hyphenation(raw_text)
        clean_text = basic_clean_text(raw_text)

        # Инициализация значений по умолчанию
        title = comic_folder
        author = ''
        description = ''
        year = ''
        language = DEFAULT_LANGUAGE
        publisher = ''
        age_marker = ''
        pages = ''
        translator = ''
        is_translation = False

        # Если есть JSON, читаем метаданные
        if json_file:
            try:
                with open(json_file, 'r', encoding='utf-8') as jf:
                    data = json.load(jf)
                    comic_data = data.get('comicbook', {})
                    title = comic_data.get('title', comic_folder)
                    description = comic_data.get('annotation', '')
                    year = get_comic_year(comic_data)
                    language = comic_data.get('language', DEFAULT_LANGUAGE)
                    age_marker = comic_data.get('age_restriction', '')
                    pages = comic_data.get('pages_count', '')
                    author = get_authors(comic_data.get('authors', []))
                    publisher = get_publisher(comic_data.get('publishers', []))
                    translator = get_translators(comic_data.get('translators', []), title)
                    # Определяем переводность: есть переводчик или автор иностранец
                    author_lower = author.lower()
                    is_translation = bool(translator) or any(x in author_lower for x in FOREIGN_AUTHORS)
            except Exception as e:
                print(f"⚠️ Ошибка чтения JSON в {comic_folder}: {e} — продолжаем с метаданными по умолчанию")

        records.append({
            'id': len(records) + 1,
            'title': title,
            'author': author,
            'author_gender': AUTHOR_GENDER_DEFAULT,
            'year': year,
            'language': language,
            'publisher': publisher,
            'age_marker': age_marker,
            'pages': pages,
            'is_translation': is_translation,
            'translator': translator,
            'narrator': '',                     # у комиксов нет чтеца
            'description': description,
            'text': clean_text,
            'type': 'comic'
        })
    return records


if __name__ == "__main__":
    comics_data = process_comics()
    if comics_data:
        df = pd.DataFrame(comics_data)
        df.to_excel("comics.xlsx", index=False)
        df.to_csv("comics.csv", index=False, encoding='utf-8-sig', quoting=csv.QUOTE_ALL)
        print(f"✅ Сохранено {len(comics_data)} комиксов в comics.csv и comics.xlsx")
    else:
        print("❌ Не найдено комиксов с TXT-файлами")