"""
extract_texts.py
Извлекает текст из EPUB и FB2 файлов, загруженных с Bookmate.
Обрабатывает папку mybooks/book, для каждой книги создаёт TXT-файл рядом с исходным.
Поддерживает правильный порядок глав из EPUB (через spine).
"""

import os
import zipfile
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup

# ------------------------------------------------------------
# Вспомогательные функции для EPUB
# ------------------------------------------------------------

def _find_opf_path_in_zip(zip_ref):
    """
    Находит путь к OPF-файлу внутри EPUB.
    Сначала пытается прочитать META-INF/container.xml,
    если не удаётся, ищет любой файл с расширением .opf.
    """
    try:
        # Читаем container.xml
        container_data = zip_ref.read('META-INF/container.xml')
        container_root = ET.fromstring(container_data)
        ns = {'c': 'urn:oasis:names:tc:opendocument:xmlns:container'}
        rootfile = container_root.find('.//c:rootfile', ns)
        if rootfile is not None:
            return rootfile.get('full-path')
    except Exception:
        # container.xml может отсутствовать или быть повреждён
        pass

    # Fallback: ищем любой .opf в корне архива
    for name in zip_ref.namelist():
        if name.endswith('.opf'):
            return name
    raise FileNotFoundError("Не найден OPF-файл в EPUB")


def _build_item_map(opf_root, opf_dir, zip_ref):
    """
    Создаёт словарь id -> полный путь внутри архива для всех текстовых файлов (XHTML, HTML, XML).
    """
    ns_opf = {'opf': 'http://www.idpf.org/2007/opf'}
    item_map = {}
    for item in opf_root.findall('.//opf:item', ns_opf):
        item_id = item.get('id')
        href = item.get('href')
        media_type = item.get('media-type', '')
        if media_type in ('application/xhtml+xml', 'text/html', 'application/xml'):
            # Строим полный путь относительно OPF-файла
            if opf_dir:
                full_path = os.path.join(opf_dir, href).replace('\\', '/')
            else:
                full_path = href
            item_map[item_id] = full_path
    return item_map


def _get_spine_order(opf_root, item_map):
    """
    Возвращает список путей к файлам глав в порядке, заданном в spine.
    """
    ns_opf = {'opf': 'http://www.idpf.org/2007/opf'}
    spine_items = []
    for itemref in opf_root.findall('.//opf:itemref', ns_opf):
        idref = itemref.get('idref')
        if idref in item_map:
            spine_items.append(item_map[idref])
    return spine_items


def extract_text_from_epub(epub_path, output_txt_path):
    """
    Извлекает текст из EPUB-файла, соблюдая порядок глав из spine.
    Сохраняет результат в output_txt_path.
    Возвращает текст как строку или None при ошибке.
    """
    try:
        with zipfile.ZipFile(epub_path, 'r') as zf:
            # 1. Находим OPF-файл
            opf_path = _find_opf_path_in_zip(zf)
            # 2. Читаем OPF
            opf_data = zf.read(opf_path)
            opf_root = ET.fromstring(opf_data)
            opf_dir = os.path.dirname(opf_path)
            # 3. Строим карту id → путь
            item_map = _build_item_map(opf_root, opf_dir, zf)
            # 4. Получаем порядок глав из spine
            spine_files = _get_spine_order(opf_root, item_map)
            if not spine_files:
                raise ValueError("Не найдено элементов в spine (нет глав)")
            # 5. Извлекаем текст из каждого файла по порядку
            text_parts = []
            for file_path in spine_files:
                try:
                    content = zf.read(file_path)
                    soup = BeautifulSoup(content, 'html.parser')
                    raw_text = soup.get_text()
                    if raw_text.strip():
                        # Очистка: заменяем переносы строк и лишние пробелы
                        cleaned = ' '.join(raw_text.split())
                        text_parts.append(cleaned)
                except Exception as e:
                    print(f"Предупреждение: не удалось прочитать {file_path}: {e}")
                    continue
            if not text_parts:
                raise ValueError("Не удалось извлечь текстовое содержимое")
            full_text = '\n\n'.join(text_parts)
            # Сохраняем
            with open(output_txt_path, 'w', encoding='utf-8') as f:
                f.write(full_text)
            print(f"✅ Извлечён текст (порядок глав сохранён): {output_txt_path}")
            return full_text
    except Exception as e:
        print(f"❌ Ошибка при обработке EPUB {epub_path}: {e}")
        return None


# ------------------------------------------------------------
# Функции для FB2
# ------------------------------------------------------------

def extract_text_from_fb2(fb2_path, output_txt_path):
    """
    Извлекает текст из FB2-файла (склеивает все абзацы <p>).
    """
    try:
        tree = ET.parse(fb2_path)
        root = tree.getroot()
        ns = {'fb': 'http://www.gribuser.ru/xml/fictionbook/2.0'}
        paragraphs = root.findall('.//fb:p', ns)
        text_parts = [p.text.strip() for p in paragraphs if p.text]
        full_text = ' '.join(text_parts)
        with open(output_txt_path, 'w', encoding='utf-8') as f:
            f.write(full_text)
        print(f"✅ Извлечён текст из FB2: {output_txt_path}")
        return full_text
    except Exception as e:
        print(f"❌ Ошибка FB2 {fb2_path}: {e}")
        return None


# ------------------------------------------------------------
# Основной процесс
# ------------------------------------------------------------

def process_books_folder(books_dir="mybooks/book"):
    """
    Обходит папку books_dir, для каждой подпапки ищет файл .epub или .fb2,
    и создаёт .txt с извлечённым текстом (если ещё не существует).
    """
    if not os.path.exists(books_dir):
        print(f"Папка {books_dir} не найдена")
        return

    for book_folder in os.listdir(books_dir):
        folder_path = os.path.join(books_dir, book_folder)
        if not os.path.isdir(folder_path):
            continue

        epub_path = None
        fb2_path = None
        for f in os.listdir(folder_path):
            full = os.path.join(folder_path, f)
            if f.endswith('.epub'):
                epub_path = full
            elif f.endswith('.fb2'):
                fb2_path = full

        if not epub_path and not fb2_path:
            print(f"Пропускаем {book_folder}: нет EPUB или FB2")
            continue

        if epub_path:
            txt_path = epub_path.replace('.epub', '.txt')
            if os.path.exists(txt_path):
                print(f"TXT уже существует: {txt_path}")
                continue
            extract_text_from_epub(epub_path, txt_path)
        elif fb2_path:
            txt_path = fb2_path.replace('.fb2', '.txt')
            if os.path.exists(txt_path):
                print(f"TXT уже существует: {txt_path}")
                continue
            extract_text_from_fb2(fb2_path, txt_path)


if __name__ == "__main__":
    process_books_folder()