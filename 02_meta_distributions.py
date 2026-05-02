"""
02_meta_distributions.py
Строит графики распределения метаинформации из eda_features.csv.
Сохраняет PNG-файлы в папку figures/.
Графики:
- тип произведения (bar)
- авторы (top-20 bar)
- издательства (top-20 bar)
- возрастной маркер (bar)
- пол автора (pie)
- год издания (histogram, если есть данные)
- переводные vs оригинальные (pie)
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
from matplotlib.ticker import MaxNLocator

# ==============================
# КОНФИГУРАЦИЯ
# ==============================
INPUT_CSV = "eda_features.csv"
OUTPUT_DIR = "figures"
DPI = 150
FIGURE_SIZE = (12, 6)
FONT_SIZE = 12
PALETTE_BAR_TYPE = ['#3498db', '#2ecc71', '#e74c3c']
PALETTE_BAR_AUTHOR = 'skyblue'
PALETTE_BAR_PUBLISHER = 'lightgreen'
PALETTE_BAR_AGE = 'salmon'
PALETTE_PIE_GENDER = ['#5dade2', '#e67e22']
PALETTE_PIE_TRANSLATION = ['#d3d3d3', '#ffdab9']

# ==============================
# ФУНКЦИИ ДЛЯ ПОСТРОЕНИЯ
# ==============================

def setup_style():
    """Настройка стилей matplotlib и seaborn."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    sns.set_style('whitegrid')
    plt.rcParams['figure.figsize'] = FIGURE_SIZE
    plt.rcParams['font.size'] = FONT_SIZE

def save_fig(filename):
    """Сохраняет текущую фигуру в папку OUTPUT_DIR с заданным DPI."""
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, filename), dpi=DPI)
    plt.close()

def plot_bar(data, title, xlabel, ylabel, color, rotation=0):
    """Строит столбчатую диаграмму."""
    plt.figure()
    data.plot(kind='bar', color=color)
    plt.title(title)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.xticks(rotation=rotation, ha='right' if rotation else 'center')
    plt.gca().yaxis.set_major_locator(MaxNLocator(integer=True))
    return plt.gcf()

# ==============================
# ОСНОВНАЯ ЛОГИКА
# ==============================

def main():
    setup_style()
    df = pd.read_csv(INPUT_CSV, encoding='utf-8-sig')

    # 1. Тип произведения
    counts_type = df['type'].value_counts()
    plot_bar(counts_type, 'Распределение по типу', 'Тип', 'Количество',
             PALETTE_BAR_TYPE, rotation=0)
    save_fig('dist_by_type.png')

    # 2. Авторы (топ-20)
    author_counts = df['author'].value_counts()
    top_n = min(20, len(author_counts))
    author_top = author_counts.head(top_n)
    plot_bar(author_top, f'Распределение по авторам (топ-{top_n})', 'Автор', 'Количество',
             PALETTE_BAR_AUTHOR, rotation=45)
    save_fig('dist_by_author.png')

    # 3. Издательства (топ-20)
    publisher_series = df['publisher'].fillna('Не указано').replace('', 'Не указано')
    publisher_counts = publisher_series.value_counts()
    top_n_pub = min(20, len(publisher_counts))
    publisher_top = publisher_counts.head(top_n_pub)
    plot_bar(publisher_top, f'Топ-{top_n_pub} издательств', 'Издательство', 'Количество',
             PALETTE_BAR_PUBLISHER, rotation=45)
    save_fig('dist_by_publisher.png')

    # 4. Возрастной маркер
    age_series = df['age_marker'].fillna('Не указано').replace('', 'Не указано')
    age_counts = age_series.value_counts()
    plot_bar(age_counts, 'Распределение по возрастному маркеру', 'Возрастной маркер', 'Количество',
             PALETTE_BAR_AGE, rotation=0)
    save_fig('dist_by_age_marker.png')

    # 5. Пол автора (круговая)
    gender_counts = df['author_gender'].value_counts()
    plt.figure()
    gender_counts.plot(kind='pie', autopct='%1.1f%%', colors=PALETTE_PIE_GENDER)
    plt.title('Распределение по полу автора')
    plt.ylabel('')
    save_fig('dist_by_gender.png')

    # 6. Год издания (гистограмма)
    years = pd.to_numeric(df['year'], errors='coerce')
    years_valid = years.dropna()
    if len(years_valid) > 0:
        plt.figure()
        plt.hist(years_valid, bins=10, edgecolor='black', alpha=0.7)
        plt.title('Распределение по году издания (доступные данные)')
        plt.xlabel('Год')
        plt.ylabel('Количество произведений')
        plt.gca().yaxis.set_major_locator(MaxNLocator(integer=True))
        save_fig('dist_by_year.png')
    else:
        print("Нет данных о годах для гистограммы.")

    # 7. Переводные vs оригинальные
    translation_counts = df['is_translation'].value_counts().rename({True: 'Перевод', False: 'Оригинал'})
    plt.figure()
    wedges, texts, autotexts = plt.pie(translation_counts,
                                       labels=translation_counts.index,
                                       autopct='%1.1f%%',
                                       colors=PALETTE_PIE_TRANSLATION,
                                       startangle=90)
    for autotext in autotexts:
        autotext.set_color('black')
        autotext.set_fontsize(11)
    plt.title('Доля переводных произведений')
    save_fig('dist_translation.png')

    print("✅ Все графики сохранены в папку figures/")

if __name__ == "__main__":
    main()