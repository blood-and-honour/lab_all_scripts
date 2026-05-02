"""
style_analyzer_small_corpus.py
Анализ внутреннего (психологического) и внешнего (телесного/космического) ужаса
по авторам для малого корпуса (объединение текстов каждого автора в один корпус).
Результат: столбчатая диаграмма и scatter plot, демонстрирующие различия в лексике.
Гипотеза: у Шелли преобладает внутренний ужас, у Лавкрафта — внешний, Блэквуд — промежуточное положение.
"""

import pandas as pd
import re
import matplotlib.pyplot as plt

# ==============================
# КОНФИГУРАЦИЯ
# ==============================
INTERNAL_SEED_FILE = "internal_horror.txt"   # словарь внутреннего ужаса
EXTERNAL_SEED_FILE = "external_horror.txt"   # словарь внешнего ужаса
TEXT_FILE = "texts_processed.csv"            # очищенные лемматизированные тексты

# Соответствие названий произведений авторам (точные строки из CSV)
AUTHOR_TITLES = {
    'Shelley': ['Франкенштейн, или Современный Прометей'],
    'Blackwood': ['Вендиго'],
    'Lovecraft': ['Зов Ктулху', 'Крысы в стенах', 'Херберт Уэст, оживляющий мертвых', 'Хребты Безумия']
}
# ==============================

def load_vocab_from_file(filepath):
    """
    Загружает словарь из текстового файла.
    Слова могут быть разделены запятыми, пробелами или переводами строк.
    Возвращает множество уникальных лемм (нижний регистр, длина > 1).
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    words = set()
    for token in re.split(r'[,\s\n]+', content):
        token = token.strip().lower()
        if token and len(token) > 1:
            words.add(token)
    return words

def coverage(text, vocab):
    """
    Вычисляет долю слов из текста, которые присутствуют в заданном словаре.
    Если текст пуст или не является строкой, возвращает 0.0.
    """
    if not isinstance(text, str) or not text.strip():
        return 0.0
    words = text.split()
    if not words:
        return 0.0
    matches = sum(1 for w in words if w in vocab)
    return matches / len(words)

# ----------------------------------------------------------------------
# 1. Загрузка словарей
print("Загрузка словарей...")
internal_vocab = load_vocab_from_file(INTERNAL_SEED_FILE)
external_vocab = load_vocab_from_file(EXTERNAL_SEED_FILE)
print(f"  Internal словарь: {len(internal_vocab)} слов")
print(f"  External словарь: {len(external_vocab)} слов")

# 2. Загрузка и фильтрация текстов
print("\nЗагрузка обработанных текстов...")
df = pd.read_csv(TEXT_FILE, encoding='utf-8-sig')
if 'processed' not in df.columns:
    raise KeyError(f"В файле {TEXT_FILE} отсутствует колонка 'processed'. Сначала выполните скрипт очистки.")

# Присваиваем авторам
df['author'] = 'other'
for author, titles in AUTHOR_TITLES.items():
    df.loc[df['title'].isin(titles), 'author'] = author

# Оставляем только нужных авторов
df = df[df['author'].isin(AUTHOR_TITLES.keys())]
print(f"Документов в анализе: {len(df)}")
print(df[['title', 'author']].to_string(index=False))

# 3. Объединение текстов по авторам и подсчёт долей
author_texts = df.groupby('author')['processed'].apply(lambda x: ' '.join(x)).reset_index()
author_texts['internal_ratio'] = author_texts['processed'].apply(lambda x: coverage(x, internal_vocab))
author_texts['external_ratio'] = author_texts['processed'].apply(lambda x: coverage(x, external_vocab))

print("\n=== ДОЛИ INTERNAL/EXTERNAL ПО АВТОРАМ (объединённые тексты) ===")
print(author_texts[['author', 'internal_ratio', 'external_ratio']].to_string(index=False))

# 4. Визуализация
# 4a. Столбчатая диаграмма (barplot)
plt.figure(figsize=(8, 5))
author_texts.plot.bar(
    x='author',
    y=['internal_ratio', 'external_ratio'],
    rot=0,
    colormap='Set2',
    edgecolor='black'
)
plt.ylabel('Доля слов в тексте')
plt.title('Доля внутренней и внешней лексики по авторам')
plt.tight_layout()
plt.savefig('horror_ratios_by_author.png', dpi=150)
plt.close()

# 4b. Точечная диаграмма (scatter) – соотношение internal vs external
plt.figure(figsize=(7, 6))
colors = {'Blackwood': 'orange', 'Lovecraft': 'green', 'Shelley': 'purple'}
for _, row in author_texts.iterrows():
    author = row['author']
    plt.scatter(row['internal_ratio'], row['external_ratio'],
                s=200, c=colors[author], label=author)
    plt.text(row['internal_ratio'] + 0.0005, row['external_ratio'] + 0.0005,
             author, fontsize=12)
plt.xlabel('Internal ratio (психологическая лексика)')
plt.ylabel('External ratio (телесная/космическая лексика)')
plt.title('Internal vs External horror по авторам')
plt.legend()
plt.tight_layout()
plt.savefig('scatter_internal_external_by_author.png', dpi=150)
plt.close()

print("\nГрафики сохранены: horror_ratios_by_author.png, scatter_internal_external_by_author.png")
print("\n✅ Готово!")