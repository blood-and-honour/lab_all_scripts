"""
topic_modeling_final_clean.py
Тематическое моделирование с BERTopic + frIDA.
Очистка: лемматизация (с исключениями), замена ё, стоп-слова NLTK + custom.
Дефисы удалены (разбиваются слова).
Вывод распределения документов с указанием типа.
"""

import pandas as pd
import re
import pymorphy3
from bertopic import BERTopic
from bertopic.representation import MaximalMarginalRelevance
from sklearn.feature_extraction.text import CountVectorizer
from sentence_transformers import SentenceTransformer
import nltk
from nltk.corpus import stopwords
from hdbscan import HDBSCAN

# ========== КОНФИГУРАЦИЯ ==========
EMBEDDING_MODEL = "ai-forever/frIDA"
USE_TRUST_REMOTE_CODE = True
NGRAM_RANGE = (1, 3)
MIN_DF = 1
MAX_DF = 1.0
MIN_CLUSTER_SIZE = 2
MIN_SAMPLES = 1
REPRESENTATION_MODEL = MaximalMarginalRelevance(diversity=0.3)
TOP_N_WORDS = 10
NO_LEMMATIZE = {'крипи', 'берни'}
USE_CUSTOM_STOPWORDS = True
CUSTOM_STOPWORDS_FILE = "stopwords-ru.txt"
# =================================

nltk.download('stopwords', quiet=True)
stop_words = set(stopwords.words('russian'))
if USE_CUSTOM_STOPWORDS:
    try:
        with open(CUSTOM_STOPWORDS_FILE, 'r', encoding='utf-8') as f:
            custom_stop = set(line.strip().lower() for line in f if line.strip())
        stop_words.update(custom_stop)
        print(f"Добавлено {len(custom_stop)} стоп-слов из {CUSTOM_STOPWORDS_FILE}")
    except FileNotFoundError:
        print("Файл stopwords-ru.txt не найден, использую только NLTK.")
print(f"Всего стоп-слов: {len(stop_words)}")

morph = pymorphy3.MorphAnalyzer()

def lemmatize_and_clean(text):
    if not isinstance(text, str):
        return ""
    text = text.lower().replace('ё', 'е')
    words = re.findall(r'[а-яa-z]+', text)
    lemmas = []
    for w in words:
        if len(w) < 3:
            continue
        if w in NO_LEMMATIZE:
            final = w
        else:
            lemma = morph.parse(w)[0].normal_form.replace('ё', 'е')
            final = lemma
        if final not in stop_words:
            lemmas.append(final)
    return ' '.join(lemmas)

df = pd.read_csv('final_all.csv', encoding='utf-8-sig')
df['text'] = df['text'].fillna('').astype(str)
print("Лемматизация и очистка текстов...")
processed = [lemmatize_and_clean(text) for text in df['text']]

non_empty = [i for i, p in enumerate(processed) if p.strip()]
if len(non_empty) != len(processed):
    print(f"⚠️ Удалено {len(processed) - len(non_empty)} пустых документов.")
    processed = [processed[i] for i in non_empty]
    df = df.iloc[non_empty].reset_index(drop=True)

print(f"Обработано документов: {len(processed)}")
if len(processed) < MIN_CLUSTER_SIZE:
    print("❌ Слишком мало документов.")
    exit(1)

df['processed'] = processed
df.to_csv('texts_processed.csv', index=False, encoding='utf-8-sig')
print("✅ Сохранён файл: texts_processed.csv")

vectorizer = CountVectorizer(
    ngram_range=NGRAM_RANGE,
    min_df=MIN_DF,
    max_df=MAX_DF,
    stop_words=None,
    lowercase=False,
    token_pattern=r'(?u)\b\w+\b'
)

hdbscan_model = HDBSCAN(
    min_cluster_size=MIN_CLUSTER_SIZE,
    min_samples=MIN_SAMPLES,
    metric='euclidean',
    cluster_selection_method='eom',
    prediction_data=True
)

print("Загрузка модели frIDA...")
embedding_model = SentenceTransformer(EMBEDDING_MODEL, trust_remote_code=USE_TRUST_REMOTE_CODE)

topic_model = BERTopic(
    embedding_model=embedding_model,
    vectorizer_model=vectorizer,
    hdbscan_model=hdbscan_model,
    representation_model=REPRESENTATION_MODEL,
    language='russian',
    verbose=True,
    calculate_probabilities=False,
    nr_topics=None,
    top_n_words=TOP_N_WORDS
)

print("Обучение модели...")
topics, _ = topic_model.fit_transform(processed)

topic_info = topic_model.get_topic_info()
print("\n=== ТЕМЫ ===")
for topic_id in topic_info['Topic'].unique():
    if topic_id != -1:
        count = topic_info[topic_info['Topic']==topic_id]['Count'].values[0]
        print(f"\nТема {topic_id} (документов: {count}):")
        words = topic_model.get_topic(topic_id)
        if words:
            print("  " + ", ".join([w for w, _ in words]))
        else:
            print("  (нет ключевых слов)")

df['topic'] = topics
df.to_excel('topic_modeling_results.excel', index=False)
df.to_csv('topic_modeling_results.csv', index=False, encoding='utf-8-sig')
print("✅ Файл topic_modeling_results сохранён в форматах .csv и .excel")

# --- РАСПРЕДЕЛЕНИЕ С ТИПАМИ ДОКУМЕНТОВ ---
print("\n=== РАСПРЕДЕЛЕНИЕ ПО ДОКУМЕНТАМ ===")
for idx, row in df.iterrows():
    print(f"{row['title']} [{row['type']}]: тема {row['topic']}")

# Визуализации
topic_model.visualize_documents(df['text'].tolist()).write_html('documents_map.html')
print("Карта документов сохранена в documents_map.html")

if len(topic_info[topic_info['Topic'] != -1]) >= 3:
    topic_model.visualize_topics().write_html('topic_viz.html')
    print("Визуализация тем сохранена в topic_viz.html")
else:
    print("Слишком мало тем (<3) для visualize_topics(), пропускаем.")

print("\n✅ Готово!")