"""Очистка и нормализация текста абзацев.

Что чистим и почему:
  * Unicode NFC, неразрывные и нулевой ширины пробелы;
  * разметка Project Gutenberg: _курсив_ в подчёркиваниях, [Illustration: …], сноски-маркеры;
  * типографика: «—» без пробелов между словами («said—and») → « — », чтобы токенизатор не склеивал слова;
    двойное тире «--» (в изданиях с ASCII-набором) → «—»; кавычки-«ёлочки» не трогаем;
  * лишние пробелы.
Регистр и пунктуацию сохраняем: для эмбеддингов это сигнал, а BM25 сам приводит к нижнему регистру.
"""
from __future__ import annotations

import re
import unicodedata


def normalize(text: str, lang: str = "en") -> str:
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\xa0", " ").replace("​", "").replace("﻿", "")
    text = re.sub(r"\[(Illustration|ILLUSTRATION)[^\]]*\]", "", text)
    text = re.sub(r"\[\d+\]", "", text)                       # маркеры сносок
    text = text.replace("_", "")
    text = re.sub(r"(?<=\w)--(?=\w)", "—", text)
    text = re.sub(r"(?<=\w)—(?=\w)", " — ", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()
