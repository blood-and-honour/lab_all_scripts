"""
check_csv.py
Утилита для быстрой проверки содержимого CSV-файлов, созданных на предыдущих этапах.
Выводит общую информацию о файле (количество записей, колонки) и первые несколько строк
с ключевыми полями (название, автор, год, тип, чтец/страницы, фрагмент текста).
"""

import pandas as pd

def check_csv(file_path, max_rows=10):
    """
    Выводит содержимое CSV-файла в удобочитаемом виде.

    Параметры:
        file_path (str): путь к CSV-файлу.
        max_rows (int): сколько первых записей показать (по умолчанию 10).
    """
    try:
        # Читаем файл с правильной кодировкой (UTF-8 с BOM, как сохраняли pandas)
        df = pd.read_csv(file_path, encoding='utf-8-sig')
        print(f"Файл: {file_path}")
        print(f"Количество записей: {len(df)}")
        print(f"Колонки: {', '.join(df.columns)}\n")

        # Показываем первые max_rows записей
        for i, row in df.head(max_rows).iterrows():
            print(f"{'=' * 60}")
            print(f"Запись {i+1}:")
            print(f"  Название: {row.get('title', '')}")
            print(f"  Автор: {row.get('author', '')}")
            print(f"  Год: {row.get('year', '')}")
            print(f"  Тип: {row.get('type', '')}")

            # Дополнительные поля, если они есть и не пусты
            if 'narrator' in df.columns and pd.notna(row.get('narrator', '')):
                print(f"  Чтец: {row['narrator']}")
            if 'pages' in df.columns and pd.notna(row.get('pages', '')) and row['pages']:
                print(f"  Страниц: {row['pages']}")

            # Выводим начало текста (первые 150 символов)
            text = str(row.get('text', ''))
            if text:
                preview = text[:150] + ('...' if len(text) > 150 else '')
                print(f"  Текст (первые 150 символов): {preview}")
            print()

    except FileNotFoundError:
        print(f"❌ Файл {file_path} не найден")
    except Exception as e:
        print(f"❌ Ошибка при чтении {file_path}: {e}")


if __name__ == "__main__":
    # Пример использования – можно раскомментировать нужные строки
    check_csv("audio.csv")
    # check_csv("books.csv")
    # check_csv("comics.csv")
    # check_csv("final_all.csv")