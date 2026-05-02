"""
check_txt.py
Проверяет наличие и базовые характеристики TXT-файлов, извлечённых из книг.
Для каждой книги в папке mybooks/book выводит:
- размер файла в байтах,
- количество слов,
- количество символов,
- первые 300 символов текста (для визуального контроля).
"""

import os

def check_txt_files(books_dir="mybooks/book"):
    """
    Обходит папки книг и анализирует TXT-файлы.

    Параметры:
        books_dir (str): путь к корневой папке с книгами (по умолчанию "mybooks/book").

    Выводит информацию в консоль, помечая каждую книгу значком ✅ или ❌.
    """
    print("Проверка TXT-файлов:\n")

    # Если указанная папка не существует, сообщаем об ошибке
    if not os.path.isdir(books_dir):
        print(f"❌ Папка {books_dir} не найдена")
        return

    for book_folder in os.listdir(books_dir):
        folder_path = os.path.join(books_dir, book_folder)
        if not os.path.isdir(folder_path):
            continue  # пропускаем файлы, а не папки

        # Ищем первый TXT-файл в папке книги
        txt_path = None
        for file_name in os.listdir(folder_path):
            if file_name.lower().endswith('.txt'):
                txt_path = os.path.join(folder_path, file_name)
                break

        if not txt_path:
            print(f"❌ {book_folder}: TXT не найден\n")
            continue

        try:
            # Получаем размер файла
            size = os.path.getsize(txt_path)

            # Читаем текст и считаем слова/символы
            with open(txt_path, 'r', encoding='utf-8') as f:
                text = f.read()
                word_count = len(text.split())
                char_count = len(text)

            # Берём первые 300 символов, заменяя переносы строк пробелами для компактности
            preview = text[:300].replace('\n', ' ')

            print(f"✅ {book_folder}")
            print(f"   Размер: {size} байт, слов: {word_count}, символов: {char_count}")
            print(f"   Начало: {preview}...\n")
        except Exception as e:
            print(f"⚠️ Ошибка при чтении {book_folder}: {e}\n")

if __name__ == "__main__":
    check_txt_files()