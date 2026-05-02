"""
build_audio_csv.py
Собирает CSV-файл с метаданными и текстом для аудиокниг.
Для каждой подпапки в mybooks/audiobook ищет JSON (метаданные) и файл транскрипции (medium_transcript.txt).
Извлекает данные, обрабатывает ручные правки для переводчиков, сохраняет результат в audio.csv и audio.xlsx.
"""

import os
import json
import pandas as pd
from pathlib import Path

# ==============================
# КОНФИГУРАЦИЯ
# ==============================
AUDIO_DIR = "mybooks/audiobook"          # корневая папка с аудиокнигами
TRANSCRIPT_FILENAME = "medium_transcript.txt"   # имя файла транскрипции (результат faster-whisper)
OUTPUT_CSV = "audio.csv"
OUTPUT_XLSX = "audio.xlsx"

# ==============================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ==============================

def clean_text(text):
    """
    Очищает текст: удаляет лишние пробелы, табуляции, переносы строк.
    Возвращает строку с единичными пробелами.
    """
    if not isinstance(text, str):
        return ""
    return ' '.join(text.split())


def get_names_from_list(items):
    """
    Извлекает имена из списка словарей, каждый из которых содержит ключ 'name'.
    Возвращает строку с именами через запятую.
    """
    if not items or not isinstance(items, list):
        return ''
    names = [item.get('name', '') for item in items if isinstance(item, dict) and item.get('name')]
    return ', '.join(names)


def get_year_from_timestamp(timestamp):
    """
    Преобразует Unix timestamp (секунды) в год (строка).
    Если timestamp невалидный, возвращает пустую строку.
    """
    if timestamp and isinstance(timestamp, (int, float)):
        try:
            return str(pd.to_datetime(timestamp, unit='s').year)
        except Exception:
            pass
    return ''


# ==============================
# ОСНОВНАЯ ОБРАБОТКА
# ==============================

def main():
    records = []

    # Проходим по всем подпапкам в AUDIO_DIR
    for folder_name in os.listdir(AUDIO_DIR):
        folder_path = Path(AUDIO_DIR) / folder_name
        if not folder_path.is_dir():
            continue

        # Ищем JSON-файл с метаданными (первый попавшийся)
        json_file = None
        for f in folder_path.glob("*.json"):
            json_file = f
            break

        transcript_file = folder_path / TRANSCRIPT_FILENAME

        # Проверяем наличие необходимых файлов
        if not json_file or not transcript_file.exists():
            print(f"⚠️ Пропускаем {folder_name}: нет JSON или {TRANSCRIPT_FILENAME}")
            continue

        # Читаем JSON
        with open(json_file, 'r', encoding='utf-8') as jf:
            data = json.load(jf)
            audio_data = data.get('audiobook', {})

        # Название книги
        title = audio_data.get('title', folder_name)

        # Ручные правки переводчиков (если в JSON нет данных)
        manual_translators = {
            "Зов Ктулху": "Юлия Шматько",
            "Хребты Безумия": "группа «Исторический роман»",
        }
        if title in manual_translators:
            translator = manual_translators[title]
        else:
            translator = get_names_from_list(audio_data.get('translators', []))

        # Извлечение метаданных
        author = get_names_from_list(audio_data.get('authors', []))
        year = get_year_from_timestamp(audio_data.get('publication_date'))
        language = audio_data.get('language', 'ru')
        publisher = get_names_from_list(audio_data.get('publishers', []))
        age_marker = audio_data.get('age_restriction', '')
        narrator = get_names_from_list(audio_data.get('narrators', []))
        description = audio_data.get('annotation', '')

        # Пол автора (все аудиокниги — мужские, т.к. Лавкрафт и др.)
        author_gender = 'м'

        # Определяем, переводное ли произведение (по наличию переводчика или по автору)
        is_translation = bool(translator) or any(
            x in author.lower() for x in ['лавкрафт', 'по', 'стивенсон', 'шелли', 'блэквуд']
        )

        # Читаем и очищаем транскрипцию
        raw_text = transcript_file.read_text(encoding='utf-8')
        text = clean_text(raw_text)

        # Формируем запись
        records.append({
            'id': len(records) + 1,
            'title': title,
            'author': author,
            'author_gender': author_gender,
            'year': year,
            'language': language,
            'publisher': publisher,
            'age_marker': age_marker,
            'pages': '',                # для аудиокниг страницы не указаны
            'is_translation': is_translation,
            'translator': translator,
            'narrator': narrator,
            'description': description,
            'text': text,
            'type': 'audiobook'
        })

    # Сохраняем результат, если есть записи
    if records:
        df = pd.DataFrame(records)
        df.to_excel(OUTPUT_XLSX, index=False)
        df.to_csv(OUTPUT_CSV, index=False, encoding='utf-8-sig')
        print(f"✅ Сохранено {len(records)} аудиокниг(-и) в {OUTPUT_CSV} и {OUTPUT_XLSX}")
    else:
        print("❌ Не найдено аудиокниг с JSON и medium_transcript.txt")


if __name__ == "__main__":
    main()