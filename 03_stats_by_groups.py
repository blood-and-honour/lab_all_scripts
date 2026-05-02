"""
03_stats_by_groups.py
Сравнение метрик по типам (boxplot) и вывод таблицы по авторам.
Сохраняет графики в figures/, а также authors_summary.csv и authors_summary.xlsx
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
from matplotlib.ticker import MaxNLocator

# ==============================
# КОНФИГУРАЦИЯ
# ==============================
INPUT_CSV = "eda_features.csv"          # исходный файл с метриками
OUTPUT_DIR = "figures"                  # папка для графиков
DPI = 150
FIG_SIZE_BOX = (10, 6)
FIG_SIZE_STRIP = (12, 6)
PALETTE_BOX = 'Set2'

# Метрики для сравнения и их подписи
METRICS = ['n_words', 'ttr_segmented', 'flesch_score', 'avg_word_len', 'fog_score']
TITLES = {
    'n_words': 'Объём текста (количество слов)',
    'ttr_segmented': 'Лексическое разнообразие (TTR)',
    'flesch_score': 'Индекс читаемости Флеша',
    'avg_word_len': 'Средняя длина слова (букв)',
    'fog_score': 'Индекс туманности Ганнинга'
}

# ==============================
# ФУНКЦИИ ДЛЯ ПОСТРОЕНИЯ
# ==============================

def setup_style():
    """Настройка стилей и создание папки для графиков."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    sns.set_style('whitegrid')
    plt.rcParams['figure.figsize'] = FIG_SIZE_BOX

def save_fig(filename):
    """Сохраняет текущую фигуру в OUTPUT_DIR с заданным DPI."""
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, filename), dpi=DPI)
    plt.close()

def plot_boxplot_by_type(df, metric, title):
    """Строит boxplot для указанной метрики по типам (book/comic/audiobook)."""
    plt.figure()
    sns.boxplot(data=df, x='type', y=metric, hue='type', palette=PALETTE_BOX, legend=False)
    plt.title(f'Сравнение по типам: {title}', fontsize=14)
    plt.xlabel('Тип')
    plt.ylabel(title)
    save_fig(f'boxplot_{metric}_by_type.png')

# ==============================
# ОСНОВНАЯ ЛОГИКА
# ==============================

def main():
    # Проверка наличия входного файла
    if not os.path.exists(INPUT_CSV):
        print(f"❌ Файл {INPUT_CSV} не найден. Запустите сначала 01_compute_metrics.py.")
        return

    df = pd.read_csv(INPUT_CSV, encoding='utf-8-sig')
    setup_style()

    # 1. Boxplot по типам для каждой метрики
    for metric in METRICS:
        if metric not in df.columns:
            print(f"⚠️ Колонка {metric} отсутствует в данных, пропускаем.")
            continue
        plot_boxplot_by_type(df, metric, TITLES[metric])

    # 2. Сводная таблица по авторам (агрегация)
    # Проверяем, какие колонки есть
    agg_dict = {
        'title': 'count',
        'n_words': 'sum',
        'ttr_segmented': 'mean',
        'flesch_score': 'mean',
        'avg_word_len': 'mean',
        'fog_score': 'mean'
    }
    # Добавляем медианы, если колонки есть
    median_cols = ['ttr_segmented', 'flesch_score']
    for col in median_cols:
        if col in df.columns:
            agg_dict[col] = lambda x: x.median()  # позже переименуем, но проще через agg с двумя функциями

    # Удобнее создать агрегацию в два этапа:
    author_stats = df.groupby('author').agg(
        n_works=('title', 'count'),
        total_words=('n_words', 'sum'),
        mean_ttr=('ttr_segmented', 'mean'),
        median_ttr=('ttr_segmented', 'median'),
        mean_flesch=('flesch_score', 'mean'),
        median_flesch=('flesch_score', 'median'),
        mean_avg_word_len=('avg_word_len', 'mean'),
        mean_fog=('fog_score', 'mean')
    ).reset_index()

    # Сохраняем таблицу (CSV + Excel)
    author_stats.to_csv('authors_summary.csv', index=False, encoding='utf-8-sig')
    author_stats.to_excel('authors_summary.xlsx', index=False)
    print("✅ Таблица по авторам сохранена в authors_summary.csv и authors_summary.xlsx")

    # 3. Точечный график для авторов (strip plot)
    plt.figure(figsize=FIG_SIZE_STRIP)
    sns.stripplot(data=df, x='author', y='n_words', hue='type', size=8, alpha=0.7)
    plt.title('Распределение объёма текста по авторам и типам', fontsize=14)
    plt.xticks(rotation=45, ha='right')
    plt.ylabel('Количество слов')
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, 'strip_n_words_by_author.png'), dpi=DPI)
    plt.close()

    print("✅ Все графики сохранены в папку figures/")

if __name__ == "__main__":
    main()