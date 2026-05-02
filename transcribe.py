"""
transcribe.py
Транскрибация аудиокниг с помощью faster-whisper (модель medium).
Для каждой папки в mybooks/audiobook обрабатывает все аудиофайлы,
склеивает распознанный текст и сохраняет результат в final_transcript.txt.
Поддерживает форматы: .m4a, .mp3, .ogg, .wav, .m4b.
"""

import os
import time
from pathlib import Path
from faster_whisper import WhisperModel

# ==============================
# КОНФИГУРАЦИЯ (изменяйте при необходимости)
# ==============================
MODEL_SIZE = "medium"          # модель: "tiny", "base", "small", "medium", "large-v3"
LANGUAGE = "ru"                # язык распознавания
AUDIO_DIR = "mybooks/audiobook"  # папка с аудиокнигами (внутри — подпапки с книгами)
DEVICE = "cuda"                # "cuda" для GPU, "cpu" для процессора
COMPUTE_TYPE = "float16"       # "float16" для GPU, "int8" для CPU (экономия памяти)
BEAM_SIZE = 5                  # размер луча при декодировании
VAD_FILTER = True              # фильтр голосовой активности (рекомендуется)
VAD_MIN_SILENCE_MS = 500       # минимальная длительность тишины для смены сегмента (мс)

# ==============================

def format_time(seconds):
    """
    Преобразует количество секунд в формат ЧЧ:ММ:СС.
    """
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def transcribe_audio_file(audio_path, model):
    """
    Распознаёт один аудиофайл и возвращает текст (или пустую строку при ошибке).

    Параметры:
        audio_path (Path): путь к аудиофайлу.
        model (WhisperModel): загруженная модель faster-whisper.

    Возвращает:
        str: распознанный текст (очищенный от лишних пробелов) или "".
    """
    file_name = audio_path.name
    file_size_mb = audio_path.stat().st_size / (1024 * 1024)
    print(f"      📄 {file_name} ({file_size_mb:.1f} MB)")

    try:
        # Выполняем транскрибацию
        segments, info = model.transcribe(
            str(audio_path),
            beam_size=BEAM_SIZE,
            language=LANGUAGE,
            vad_filter=VAD_FILTER,
            vad_parameters=dict(min_silence_duration_ms=VAD_MIN_SILENCE_MS)
        )
        # Склеиваем все сегменты, разделяя двойным пробелом (сохраняет структуру)
        full_text = " ".join([segment.text for segment in segments])
        print(f"      ✅ Распознано символов: {len(full_text)}")
        return full_text
    except Exception as e:
        print(f"      ❌ Ошибка: {e}")
        return ""


def process_book_folder(audio_dir, model, folder_name):
    """
    Обрабатывает одну папку с аудиокнигой.

    Параметры:
        audio_dir (str): корневая папка с аудиокнигами.
        model (WhisperModel): загруженная модель.
        folder_name (str): имя подпапки (название книги).

    Возвращает:
        dict: {'status': 'success'|'skip'|'error'}
    """
    folder_path = Path(audio_dir) / folder_name
    output_txt = folder_path / "final_transcript.txt"

    # Пропускаем, если результат уже существует (не перезаписываем)
    if output_txt.exists():
        print(f"   ✅ Транскрипция уже существует")
        return {'status': 'skip'}

    # Собираем все аудиофайлы (поддерживаемые расширения)
    audio_files = []
    for ext in ['.m4a', '.mp3', '.ogg', '.wav', '.m4b']:
        audio_files.extend(folder_path.glob(f"*{ext}"))
    audio_files.sort()  # сортируем для воспроизводимости порядка

    if not audio_files:
        print(f"   ⚠️ Нет аудиофайлов в папке {folder_name}")
        return {'status': 'skip'}

    print(f"   Найдено файлов: {len(audio_files)}")
    full_text = ""
    success_count = 0
    start_total = time.time()

    # Обрабатываем каждый аудиофайл по очереди
    for i, audio_file in enumerate(audio_files, 1):
        print(f"   🎵 [{i}/{len(audio_files)}] {audio_file.name} ({audio_file.stat().st_size / (1024*1024):.1f} MB)")
        start_file = time.time()
        text = transcribe_audio_file(audio_file, model)
        elapsed = time.time() - start_file

        if text:
            full_text += text + "\n\n"
            success_count += 1
            print(f"       ⏱️  Затрачено времени: {format_time(elapsed)}")
        else:
            print(f"       ⚠️ Файл не распознан (пустой результат)")

    if full_text:
        # Сохраняем результат в файл UTF-8
        output_txt.write_text(full_text, encoding='utf-8')
        total_elapsed = time.time() - start_total
        print(f"   💾 Сохранено в {output_txt.name} (обработано {success_count}/{len(audio_files)} файлов) за {format_time(total_elapsed)}")
        return {'status': 'success'}
    else:
        print(f"   ❌ Не удалось распознать ни одного файла в {folder_name}")
        return {'status': 'error'}


def main():
    """Главная функция: загружает модель и запускает обработку всех папок с аудиокнигами."""
    print("=" * 70)
    print("🎙️  ТРАНСКРИБАЦИЯ АУДИОКНИГ (faster-whisper)")
    print("=" * 70)
    print(f"   Модель: {MODEL_SIZE}")
    print(f"   Язык: {LANGUAGE}")
    print(f"   Папка: {AUDIO_DIR}")
    print(f"   Устройство: {DEVICE}, тип вычислений: {COMPUTE_TYPE}")
    print("-" * 70)

    if not os.path.exists(AUDIO_DIR):
        print(f"❌ Папка {AUDIO_DIR} не найдена")
        return

    # Загружаем модель Whisper (один раз для всех книг)
    print("Загрузка модели...")
    model = WhisperModel(MODEL_SIZE, device=DEVICE, compute_type=COMPUTE_TYPE)
    print("Модель загружена.\n")

    # Получаем список подпапок (каждая подпапка — одна аудиокнига)
    folders = [f for f in os.listdir(AUDIO_DIR)
               if os.path.isdir(os.path.join(AUDIO_DIR, f))]
    total = len(folders)
    stats = {'success': 0, 'skip': 0, 'error': 0}

    for idx, folder in enumerate(folders, 1):
        print(f"\n{'─' * 60}")
        print(f"[{idx}/{total}] 📁 Обработка папки: {folder}")
        res = process_book_folder(AUDIO_DIR, model, folder)
        stats[res['status']] += 1

    # Итоговая статистика
    print("\n" + "=" * 70)
    print("📊 ИТОГОВАЯ СТАТИСТИКА")
    print("=" * 70)
    print(f"   ✅ Успешно: {stats['success']}")
    print(f"   ⏭️  Пропущено (уже есть): {stats['skip']}")
    print(f"   ❌ Ошибок: {stats['error']}")
    print("=" * 70)


if __name__ == "__main__":
    main()