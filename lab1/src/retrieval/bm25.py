"""Лексический поиск BM25 со стеммингом (Snowball) — baseline и вторая половина гибрида."""
from __future__ import annotations

import re

import snowballstemmer
from rank_bm25 import BM25Okapi

_TOKEN = re.compile(r"\w+", re.UNICODE)
_STOP = set("""a an and are as at be been but by for from had has have he her his i if in into is it its me my
no not of on or our she so that the their them then there they this to upon us was we were what when which who
will with would you your said""".split())


class BM25Index:
    def __init__(self, texts: list[str], lang: str = "ru"):
        self.stem = snowballstemmer.stemmer({"ru": "russian", "ro": "romanian"}.get(lang, "english"))
        self.bm25 = BM25Okapi([self.tokenize(t) for t in texts])

    def tokenize(self, text: str) -> list[str]:
        toks = [t for t in _TOKEN.findall(text.lower().replace("ё", "е")) if t not in _STOP]
        return self.stem.stemWords(toks)

    def search(self, query: str, k: int) -> list[tuple[int, float]]:
        scores = self.bm25.get_scores(self.tokenize(query))
        order = scores.argsort()[::-1][:k]
        return [(int(i), float(scores[i])) for i in order if scores[i] > 0]
