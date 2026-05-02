"""
merge_all.py
Объединяет три CSV-файла (books.csv, comics.csv, audio.csv) в один итоговый датасет final_all.csv.
Добавляет колонку type (book/comic/audiobook) и перенумеровывает id.
Сохраняет также Excel-версию.
"""

import pandas as pd

# Названия файлов (можно изменить при необходимости)
BOOKS_FILE = "books.csv"
COMICS_FILE = "comics.csv"
AUDIO_FILE = "audio.csv"
OUTPUT_CSV = "final_all.csv"
OUTPUT_XLSX = "final_all.xlsx"

def main():
    """Загружает три CSV, объединяет их, перенумеровывает id и сохраняет."""
    try:
        books = pd.read_csv(BOOKS_FILE, encoding='utf-8-sig')
        comics = pd.read_csv(COMICS_FILE, encoding='utf-8-sig')
        audio = pd.read_csv(AUDIO_FILE, encoding='utf-8-sig')
    except FileNotFoundError as e:
        print(f"❌ Не найден один из файлов: {e}")
        return

    # Объединяем (предполагается, что колонки одинаковы)
    final_df = pd.concat([books, comics, audio], ignore_index=True)

    # Перенумеровываем id последовательно от 1 до N
    final_df['id'] = range(1, len(final_df) + 1)

    # Сохраняем в CSV и Excel
    final_df.to_csv(OUTPUT_CSV, index=False, encoding='utf-8-sig')
    final_df.to_excel(OUTPUT_XLSX, index=False)

    print(f"\n✅ Объединённый датасет сохранён в {OUTPUT_CSV} и {OUTPUT_XLSX}")
    print(f"   Всего записей: {len(final_df)}")
    print("\n📊 СТРУКТУРА ОБЪЕДИНЁННОГО ДАТАСЭТА (первые 5 строк, выборочные колонки):")
    # Показываем первые 5 строк для наглядности
    preview_cols = ['type', 'title', 'author', 'year', 'pages', 'narrator']
    print(final_df[preview_cols].head(5).to_string(index=False))

if __name__ == "__main__":
    main()