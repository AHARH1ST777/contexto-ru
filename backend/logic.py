import os
import urllib.request
import random
import numpy as np
from navec import Navec
import pymorphy3

class WordGameLogic:
    def __init__(self):
        print("--- Инициализация Logic ---")
        self.morph = pymorphy3.MorphAnalyzer()
        
        # 1. Загружаем Navec (база векторов)
        self.model_path = 'navec_hudlit_v1_12B_500K_300d_100q.tar'
        self._download_file_if_needed(
            self.model_path, 
            'https://storage.yandexcloud.net/natasha-navec/packs/navec_hudlit_v1_12B_500K_300d_100q.tar'
        )
        print("Загрузка векторов Navec...")
        self.navec = Navec.load(self.model_path)
        
        # 2. Загружаем список ХОРОШИХ слов для загадывания
        # Используем список частотных существительных (без мусора)
        self.words_file = 'russian_nouns.txt'
        # Ссылка на список из 5000 популярных существительных
        self._download_file_if_needed(
            self.words_file,
            'https://raw.githubusercontent.com/Harrix/Russian-Nouns/main/dist/russian_nouns.txt'
        )
        
        print("Подготовка словаря для загадывания...")
        self.secret_words = []
        with open(self.words_file, 'r', encoding='utf-8') as f:
            for line in f:
                word = line.strip().lower()
                # Проверяем, есть ли вектор для этого слова
                if word in self.navec and len(word) > 2:
                    self.secret_words.append(word)
        
        # Берем топ-3000 самых популярных из этого списка (они там обычно по алфавиту, но частотные словари лучше)
        # В данном списке слова просто списком. Перемешаем их потом.
        print(f"Готово! Доступно {len(self.secret_words)} слов для загадывания.")

        # 3. Подготавливаем матрицу ВСЕХ слов Navec для ранжирования
        # Нам всё еще нужно сравнивать догадку со ВСЕМИ словами языка, 
        # чтобы правильно посчитать ранг (насколько близко).
        # Но фильтруем совсем уж мусор.
        print("Подготовка матрицы для сравнения (займет время)...")
        self.all_vocab_words = []
        self.embeddings = []
        
        # Берем 100 000 слов из Navec
        for word in self.navec.vocab.words[:100000]:
            if len(word) > 2 and self._is_cyrillic(word):
                self.all_vocab_words.append(word)
                vec = self.navec[word]
                self.embeddings.append(vec / np.linalg.norm(vec))
        
        self.embeddings = np.array(self.embeddings)
        print("Система готова!")

    def _is_cyrillic(self, word):
        return all('а' <= c <= 'я' or c == 'ё' or c == '-' for c in word)

    def _download_file_if_needed(self, path, url):
        if not os.path.exists(path):
            print(f"Скачиваю {path}...")
            try:
                urllib.request.urlretrieve(url, path)
            except Exception as e:
                print(f"Ошибка скачивания {path}: {e}")
                # Создадим пустой файл, чтобы не падало, но это плохо
                with open(path, 'w') as f: pass

    def get_random_word(self):
        # Выбираем случайное слово из нашего чистого списка
        return random.choice(self.secret_words)

    def get_word_rank(self, target_word: str, guess_word: str):
        guess_word = guess_word.lower().strip()
        
        # 1. Нормализация (елка -> ёлка, столы -> стол)
        parsed = self.morph.parse(guess_word)[0]
        normalized_guess = parsed.normal_form
        
        # 2. Проверка на часть речи
        is_noun = any('NOUN' in p.tag for p in self.morph.parse(normalized_guess))
        if not is_noun:
             return None, f"Слово '{guess_word}' не является существительным"

        # 3. Проверка наличия в базе
        if normalized_guess not in self.navec:
            return None, "Я не знаю такого слова"

        # 4. Считаем ранги
        target_vec = self.navec[target_word] # target_word у нас точно есть и он нормальный
        guess_vec = self.navec[normalized_guess]
        
        target_vec = target_vec / np.linalg.norm(target_vec)
        guess_vec = guess_vec / np.linalg.norm(guess_vec)

        similarity = np.dot(target_vec, guess_vec)
        
        # Считаем ранг относительно ВСЕХ слов
        all_scores = np.dot(self.embeddings, target_vec)
        count_better = np.sum(all_scores > similarity)
        
        return int(count_better + 1), float(similarity), str(normalized_guess)

game_logic = WordGameLogic()
