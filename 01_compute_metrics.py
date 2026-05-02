"""
01_compute_metrics.py
Вычисляет текстовые метрики для каждого произведения из final_all.csv.
Метрики включают:
- объёмные характеристики (символы, слова, предложения, слоги),
- статистику длины слова,
- лексическое разнообразие (сегментированный TTR),
- индексы читаемости (Флеш, Фог),
- частеречный состав (9 категорий).
Результат сохраняется в eda_features.csv и eda_features.xlsx.
"""

import pandas as pd
import numpy as np
import re
import razdel
import pymorphy3
from tqdm import tqdm
import warnings
warnings.filterwarnings('ignore')

# ==============================
# КОНФИГУРАЦИЯ
# ==============================
INPUT_FILE = "final_all.csv"
OUTPUT_CSV = "eda_features.csv"
OUTPUT_XLSX = "eda_features.xlsx"
TTR_SEGMENT_SIZE = 500           # размер сегмента для сегментированного TTR
# Список гласных для подсчёта слогов (включая ё, но она будет заменена)
VOWELS = 'аеёиоуыэюя'

# ==============================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ==============================

def count_syllables(word: str) -> int:
    """Подсчёт слогов в слове по количеству гласных букв."""
    return sum(1 for ch in word.lower() if ch in VOWELS)


def segment_ttr(words_list, segment_size=TTR_SEGMENT_SIZE):
    """
    Вычисляет средний TTR методом сегментации (Mean Segmental TTR).
    Разбивает список слов на сегменты фиксированной длины,
    вычисляет TTR для каждого сегмента и возвращает среднее.

    Возвращает:
        tuple: (средний TTR, список TTR по сегментам)
    """
    if not words_list:
        return np.nan, []
    n_words = len(words_list)
    if n_words < segment_size:
        unique = len(set(words_list))
        ttr = unique / n_words if n_words > 0 else np.nan
        return ttr, [ttr]
    n_segments = n_words // segment_size + (1 if n_words % segment_size != 0 else 0)
    ttrs = []
    for i in range(n_segments):
        start = i * segment_size
        end = min(start + segment_size, n_words)
        seg = words_list[start:end]
        unique = len(set(seg))
        ttr = unique / len(seg)
        ttrs.append(ttr)
    return np.mean(ttrs), ttrs


def pos_distribution(text, morph):
    """
    Выполняет частеречный разбор текста и возвращает доли частей речи.

    Категории:
        noun       - существительные (NOUN)
        adj        - прилагательные (ADJF, ADJS)
        verb       - глаголы (VERB) + инфинитивы (INFN)
        participle - причастия (PRTF, PRTS)
        gerund     - деепричастия (GRND)
        adverb     - наречия (ADVB)
        numeral    - числительные (NUMR)
        pronoun    - местоимения (NPRO)
        function   - служебные (PREP, CONJ, PRCL, INTJ) + всё остальное

    Возвращает:
        dict: {категория: доля}
    """
    tokens = list(razdel.tokenize(text))
    if not tokens:
        return {}

    pos_counts = {
        'noun': 0, 'adj': 0, 'verb': 0, 'participle': 0, 'gerund': 0,
        'adverb': 0, 'numeral': 0, 'pronoun': 0, 'function': 0
    }
    total = 0

    for token in tokens:
        word = token.text
        clean_word = re.sub(r"[^\w\'-]", "", word.lower())
        if not clean_word or clean_word.isdigit():
            continue
        parsed = morph.parse(clean_word)[0]
        tag = parsed.tag
        pos = tag.POS
        total += 1

        if pos == 'NOUN':
            pos_counts['noun'] += 1
        elif pos in ('ADJF', 'ADJS'):
            pos_counts['adj'] += 1
        elif pos == 'VERB':
            pos_counts['verb'] += 1
        elif pos == 'INFN':
            pos_counts['verb'] += 1      # инфинитивы в глаголы
        elif pos in ('PRTF', 'PRTS'):
            pos_counts['participle'] += 1
        elif pos == 'GRND':
            pos_counts['gerund'] += 1
        elif pos == 'ADVB':
            pos_counts['adverb'] += 1
        elif pos == 'NUMR':
            pos_counts['numeral'] += 1
        elif pos == 'NPRO':
            pos_counts['pronoun'] += 1
        elif pos in ('PREP', 'CONJ', 'PRCL', 'INTJ'):
            pos_counts['function'] += 1
        else:
            # Неизвестные теги (например, композиты) относим к служебным
            pos_counts['function'] += 1

    # Нормировка
    if total > 0:
        for k in pos_counts:
            pos_counts[k] = round(pos_counts[k] / total, 4)
    return pos_counts


def get_empty_metrics():
    """Возвращает словарь с пустыми значениями метрик (для случаев отсутствия текста)."""
    return {
        'n_chars': 0, 'n_words': 0, 'n_unique': 0, 'n_sentences': 0,
        'avg_word_len': np.nan, 'min_word_len': np.nan, 'max_word_len': np.nan,
        'median_word_len': np.nan, 'std_word_len': np.nan,
        'n_syllables': 0, 'ttr_segmented': np.nan, 'flesch_score': np.nan, 'fog_score': np.nan,
        'pos_noun': np.nan, 'pos_adj': np.nan, 'pos_verb': np.nan, 'pos_participle': np.nan,
        'pos_gerund': np.nan, 'pos_adverb': np.nan, 'pos_numeral': np.nan,
        'pos_pronoun': np.nan, 'pos_function': np.nan
    }


# ==============================
# ОСНОВНОЙ ПРОЦЕСС
# ==============================

def main():
    print("Загрузка final_all.csv...")
    df = pd.read_csv(INPUT_FILE, encoding='utf-8-sig')
    print(f"Загружено записей: {len(df)}")
    df['text'] = df['text'].fillna('').astype(str)

    print("Загрузка pymorphy3...")
    morph = pymorphy3.MorphAnalyzer()

    results = []
    tqdm.pandas(desc="Обработка текстов")

    for idx, row in tqdm(df.iterrows(), total=len(df)):
        text = row['text']
        record = row.to_dict()

        if not text.strip():
            # Текст пуст – заполняем метрики NaN
            record.update(get_empty_metrics())
            results.append(record)
            continue

        # ---- Токенизация и очистка слов ----
        tokens = list(razdel.tokenize(text))
        clean_words = []
        for token in tokens:
            w = re.sub(r"[^\w\'-]", "", token.text.lower())
            if w and not w.isdigit():
                clean_words.append(w)

        n_words = len(clean_words)
        if n_words == 0:
            # Нет значащих слов после очистки
            record.update(get_empty_metrics())
            results.append(record)
            continue

        n_unique = len(set(clean_words))
        lengths = [len(w) for w in clean_words]
        avg_len = np.mean(lengths)
        min_len = np.min(lengths)
        max_len = np.max(lengths)
        median_len = np.median(lengths)
        std_len = np.std(lengths)
        syllables = sum(count_syllables(w) for w in clean_words)

        # Предложения
        sents = list(razdel.sentenize(text))
        n_sentences = len(sents) if sents else 1

        # TTR сегментный
        ttr_seg, _ = segment_ttr(clean_words)

        # Индексы читаемости
        flesch = np.nan
        fog = np.nan
        if n_sentences > 0 and n_words > 0:
            flesch = 206.835 - 1.3 * (n_words / n_sentences) - 60.1 * (syllables / n_words)
            complex_words = sum(1 for w in clean_words if count_syllables(w) >= 3)
            fog = 0.4 * ((n_words / n_sentences) + 100 * (complex_words / n_words))

        # Частеречный состав
        pos_dict = pos_distribution(text, morph)

        # Заполняем запись
        record.update({
            'n_chars': len(text),
            'n_words': n_words,
            'n_unique': n_unique,
            'n_sentences': n_sentences,
            'avg_word_len': avg_len,
            'min_word_len': min_len,
            'max_word_len': max_len,
            'median_word_len': median_len,
            'std_word_len': std_len,
            'n_syllables': syllables,
            'ttr_segmented': ttr_seg,
            'flesch_score': flesch,
            'fog_score': fog,
            'pos_noun': pos_dict.get('noun', np.nan),
            'pos_adj': pos_dict.get('adj', np.nan),
            'pos_verb': pos_dict.get('verb', np.nan),
            'pos_participle': pos_dict.get('participle', np.nan),
            'pos_gerund': pos_dict.get('gerund', np.nan),
            'pos_adverb': pos_dict.get('adverb', np.nan),
            'pos_numeral': pos_dict.get('numeral', np.nan),
            'pos_pronoun': pos_dict.get('pronoun', np.nan),
            'pos_function': pos_dict.get('function', np.nan),
        })
        results.append(record)

    # Формируем итоговый DataFrame
    df_metrics = pd.DataFrame(results)
    # Исходные колонки, исключая 'text'
    original_cols = [c for c in df.columns if c != 'text']
    new_cols = [
        'n_chars', 'n_words', 'n_unique', 'n_sentences',
        'avg_word_len', 'min_word_len', 'max_word_len', 'median_word_len', 'std_word_len',
        'n_syllables', 'ttr_segmented', 'flesch_score', 'fog_score',
        'pos_noun', 'pos_adj', 'pos_verb', 'pos_participle', 'pos_gerund',
        'pos_adverb', 'pos_numeral', 'pos_pronoun', 'pos_function'
    ]
    final_cols = [c for c in original_cols if c in df_metrics.columns] + new_cols
    df_metrics = df_metrics[final_cols]

    df_metrics.to_csv(OUTPUT_CSV, index=False, encoding='utf-8-sig')
    df_metrics.to_excel(OUTPUT_XLSX, index=False)
    print(f"\n✅ Сохранены {OUTPUT_CSV} и {OUTPUT_XLSX} с {len(df_metrics)} записями.")


if __name__ == "__main__":
    main()