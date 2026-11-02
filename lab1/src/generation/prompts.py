"""Промпты генерации. Сравниваются в эксперименте: basic vs strict.

Корпус — английский текст, вопросы могут быть на английском или русском: модель отвечает на языке вопроса.
"""
from __future__ import annotations

import re

REFUSAL = {"en": "The provided passages do not contain the answer to this question.",
           "ru": "В найденных фрагментах книг нет ответа на этот вопрос."}


def lang_of(text: str) -> str:
    return "ru" if re.search(r"[а-яё]", text.lower()) else "en"


SYSTEM = {
    "basic": (
        "You are an assistant for questions about the Sherlock Holmes stories by Arthur Conan Doyle. "
        "Answer the user's question using the provided passages. Answer in {lang_name}."
    ),
    "strict": (
        "You are a reference system for the Sherlock Holmes stories by Arthur Conan Doyle.\n"
        "Rules:\n"
        "1. Answer ONLY from the numbered passages in the CONTEXT block. Do not use your own knowledge of the "
        "stories, films, TV series or other books.\n"
        "2. After each claim put the number of the supporting passage in square brackets, e.g. [1] or [2][3].\n"
        "3. If the passages do not contain the answer, reply with exactly one sentence: «{refusal}» — no citations, "
        "no guesses. If only part of the answer is present, answer that part and say plainly what is missing.\n"
        "4. Name the story (and chapter, if given) you rely on. Copy names, numbers and places exactly.\n"
        "5. Be concise (2–6 sentences). Answer in the language of the question: {lang_name}."
    ),
}


def build_context(hits) -> str:
    parts = []
    for n, h in enumerate(hits, 1):
        c = h.chunk
        parts.append(f"[{n}] {' › '.join(c['section'])}\n{c['body']}")
    return "\n\n".join(parts)


def build_messages(question: str, hits, prompt: str = "strict") -> list[dict]:
    lang = lang_of(question)
    system = SYSTEM[prompt].format(refusal=REFUSAL[lang], lang_name="Russian" if lang == "ru" else "English")
    # язык ответа называем явно и в конце сообщения: на длинном контексте Qwen2.5 иначе переходит на китайский
    user = f"CONTEXT:\n{build_context(hits)}\n\nQUESTION: {question}\n\n(Answer in {'Russian' if lang == 'ru' else 'English'}.)"
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
