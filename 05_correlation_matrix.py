"""
05_correlation_matrix.py
Вычисляет корреляционную матрицу Пирсона для числовых метрик из eda_features.csv.
Строит тепловую карту (heatmap) и сохраняет таблицу корреляций.
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os

# ==============================
# КОНФИГУРАЦИЯ
# ==============================
INPUT_CSV = "eda_features.csv"
OUTPUT_CSV = "correlation_matrix.csv"
OUTPUT_XLSX = "correlation_matrix.xlsx"
OUTPUT_PNG = "figures/correlation_matrix.png"
FIGURE_SIZE = (10, 8)
HEATMAP_CMAP = "coolwarm"
HEATMAP_FMT = ".2f"
CORR_METHOD = "pearson"
DPI = 150

# Список метрик, включаемых в корреляционный анализ
DEFAULT_METRICS = [
    'n_words', 'n_sentences', 'avg_word_len', 'std_word_len',
    'ttr_segmented', 'flesch_score', 'fog_score', 'n_syllables'
]
# pages добавляется, если присутствует в данных

# ==============================
# ОСНОВНАЯ ЛОГИКА
# ==============================

def main():
    os.makedirs('figures', exist_ok=True)

    # Загрузка данных
    df = pd.read_csv(INPUT_CSV, encoding='utf-8-sig')

    # Формируем список колонок для корреляции
    numeric_cols = [c for c in DEFAULT_METRICS if c in df.columns]
    if 'pages' in df.columns and df['pages'].notna().any():
        numeric_cols.append('pages')

    if len(numeric_cols) < 2:
        print("❌ Недостаточно числовых колонок для построения корреляционной матрицы.")
        return

    df_numeric = df[numeric_cols].dropna()

    # Вычисляем корреляционную матрицу
    corr = df_numeric.corr(method=CORR_METHOD)

    # Сохраняем таблицу корреляций
    corr.to_csv(OUTPUT_CSV, encoding='utf-8-sig')
    corr.to_excel(OUTPUT_XLSX, index=False)
    print(f"✅ Таблица корреляций сохранена в {OUTPUT_CSV} и {OUTPUT_XLSX}")

    # Строим тепловую карту
    plt.figure(figsize=FIGURE_SIZE)
    sns.heatmap(corr,
                annot=True,
                fmt=HEATMAP_FMT,
                cmap=HEATMAP_CMAP,
                square=True,
                linewidths=0.5,
                cbar_kws={"shrink": 0.8})
    plt.title('Корреляционная матрица метрик', fontsize=14)
    plt.tight_layout()
    plt.savefig(OUTPUT_PNG, dpi=DPI)
    plt.close()
    print(f"✅ Тепловая карта сохранена в {OUTPUT_PNG}")

if __name__ == "__main__":
    main()