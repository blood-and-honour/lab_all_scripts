"""
04_frequency_analysis.py
Частотный анализ слов с лемматизацией и исключениями.
Стоп-слова: NLTK + stopwords-ru.txt.
Двойная замена ё→е, удаление слов короче 3 букв.
Сохраняет топ-30 слов в CSV и XLSX, строит wordcloud для всего корпуса и по типам.
"""

import pandas as pd
import re
from collections import Counter
from wordcloud import WordCloud
import matplotlib.pyplot as plt
import os
from razdel import tokenize
import nltk
from nltk.corpus import stopwords
import pymorphy3

# ==============================
# КОНФИГУРАЦИЯ
# ==============================
INPUT_CSV = "final_all.csv"                  # исходный датасет с текстами
STOPWORDS_FILE = "stopwords-ru.txt"          # дополнительный стоп-лист
OUTPUT_TABLES_DIR = "freq_tables"            # папка для CSV/XLSX с топ-30
OUTPUT_FIGURES_DIR = "figures"               # папка для wordcloud-изображений
WORDCLOUD_WIDTH = 800
WORDCLOUD_HEIGHT = 400
WORDCLOUD_BG_COLOR = "white"
WORDCLOUD_COLORMAP = "viridis"
WORDCLOUD_MAX_WORDS = 200
WORDCLOUD_RANDOM_STATE = 42
TOP_N = 30
MIN_WORD_LENGTH = 3
NO_LEMMATIZE = {'крипи', 'берни'}      # слова, которые не нужно лемматизировать

# Специальные суффиксы для аудиокниг (Лавкрафт)
AUDIOBOOK_SUFFIX = "audiobook_lovecraft"
AUDIOBOOK_TITLE = "Облако слов: аудиокниги (Лавкрафт)"

# ==============================
# ПОДГОТОВКА СТОП-СЛОВ
# ==============================
def load_stopwords():
    """Загружает стоп-слова из NLTK и из внешнего файла."""
    try:
        nltk.data.find('corpora/stopwords')
    except LookupError:
        nltk.download('stopwords')
    stop_words_nltk = set(stopwords.words('russian'))
    print(f"Стоп-слов NLTK: {len(stop_words_nltk)}")

    try:
        with open(STOPWORDS_FILE, 'r', encoding='utf-8') as f:
            stop_words_custom = set(line.strip().lower() for line in f if line.strip())
        print(f"Стоп-слов из {STOPWORDS_FILE}: {len(stop_words_custom)}")
    except FileNotFoundError:
        print(f"Файл {STOPWORDS_FILE} не найден, используем только NLTK.")
        stop_words_custom = set()

    stop_words = stop_words_nltk.union(stop_words_custom)
    print(f"Всего уникальных стоп-слов: {len(stop_words)}")
    return stop_words

# ==============================
# ФУНКЦИИ ОБРАБОТКИ ТЕКСТА
# ==============================
def remove_yo(text):
    """Замена 'ё' на 'е'."""
    return text.replace('ё', 'е').replace('Ё', 'Е')

def lemmatize_token(word, morph):
    """Лемматизация с последующей заменой ё→е."""
    lemma = morph.parse(word)[0].normal_form
    return remove_yo(lemma)

def tokenize_and_lemmatize(text, stop_words, morph):
    """
    Токенизация, замена ё, опциональная лемматизация (с исключениями),
    удаление стоп-слов и коротких слов.
    """
    text = remove_yo(text)
    # Дефисы заменяем пробелом (на случай переносов)
    text = text.replace('-', ' ')
    tokens = []
    for token in tokenize(text):
        # Оставляем буквы, дефис, апостроф
        word = re.sub(r"[^\w\-']", "", token.text.lower())
        if not word or word.isdigit():
            continue
        if len(word) < MIN_WORD_LENGTH:
            continue
        # Исключения: не лемматизируем
        if word in NO_LEMMATIZE:
            final = word
        else:
            final = lemmatize_token(word, morph)
        if final not in stop_words:
            tokens.append(final)
    return tokens

def get_top_n(tokens, n=TOP_N):
    """Возвращает топ-N самых частотных слов."""
    return Counter(tokens).most_common(n)

def save_wordcloud(tokens, title, filename):
    """Создаёт и сохраняет облако слов."""
    wc = WordCloud(width=WORDCLOUD_WIDTH, height=WORDCLOUD_HEIGHT,
                   background_color=WORDCLOUD_BG_COLOR,
                   colormap=WORDCLOUD_COLORMAP,
                   max_words=WORDCLOUD_MAX_WORDS,
                   random_state=WORDCLOUD_RANDOM_STATE)
    wc.generate(' '.join(tokens))
    plt.figure(figsize=(10, 5))
    plt.imshow(wc, interpolation='bilinear')
    plt.axis('off')
    plt.title(title, fontsize=14)
    plt.tight_layout()
    plt.savefig(filename, dpi=150)
    plt.close()

def save_top30(df_words, base_name):
    """Сохраняет датафрейм с топ-30 в CSV и XLSX."""
    csv_path = os.path.join(OUTPUT_TABLES_DIR, f"{base_name}.csv")
    xlsx_path = os.path.join(OUTPUT_TABLES_DIR, f"{base_name}.xlsx")
    df_words.to_csv(csv_path, index=False, encoding='utf-8-sig')
    df_words.to_excel(xlsx_path, index=False)

# ==============================
# ОСНОВНОЙ ПРОЦЕСС
# ==============================
def main():
    # Создаём папки
    os.makedirs(OUTPUT_TABLES_DIR, exist_ok=True)
    os.makedirs(OUTPUT_FIGURES_DIR, exist_ok=True)

    # Загружаем стоп-слова
    stop_words = load_stopwords()

    # Инициализируем морфологию
    print("Загрузка pymorphy3...")
    morph = pymorphy3.MorphAnalyzer()

    # Загружаем данные
    print("Загрузка final_all.csv...")
    df = pd.read_csv(INPUT_CSV, encoding='utf-8-sig')
    df['text'] = df['text'].fillna('').astype(str)

    # --- Весь корпус ---
    all_tokens = []
    for text in df['text']:
        all_tokens.extend(tokenize_and_lemmatize(text, stop_words, morph))
    top_all = get_top_n(all_tokens)
    df_all = pd.DataFrame(top_all, columns=['слово', 'частота'])
    save_top30(df_all, "top30_all")
    save_wordcloud(all_tokens, "Облако слов: весь корпус",
                   os.path.join(OUTPUT_FIGURES_DIR, "wordcloud_all.png"))

    # --- По типам ---
    for typ in df['type'].unique():
        sub_texts = df[df['type'] == typ]['text']
        tokens = []
        for text in sub_texts:
            tokens.extend(tokenize_and_lemmatize(text, stop_words, morph))
        top = get_top_n(tokens)
        df_typ = pd.DataFrame(top, columns=['слово', 'частота'])

        if typ == 'audiobook':
            suffix = AUDIOBOOK_SUFFIX
            title_wc = AUDIOBOOK_TITLE
        else:
            suffix = typ
            title_wc = f"Облако слов: {typ}"

        save_top30(df_typ, f"top30_{suffix}")
        save_wordcloud(tokens, title_wc,
                       os.path.join(OUTPUT_FIGURES_DIR, f"wordcloud_{suffix}.png"))

    print("✅ Частотный анализ завершён. Файлы сохранены в freq_tables/ и figures/.")

if __name__ == "__main__":
    main()