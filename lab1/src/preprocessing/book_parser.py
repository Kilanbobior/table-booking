"""Разбиение книги Project Gutenberg на структурные единицы: рассказы (сборники) и главы (повести).

Вёрстка книг разная («I. A SCANDAL IN BOHEMIA», «CHAPTER I.» + «MR. SHERLOCK HOLMES.» на следующей строке,
«Chapter 1.», «I» + «THE ADVENTURE OF …»), поэтому опираемся на то, что есть почти в каждой книге, — оглавление:
  1) находим «Contents»; его пункты — строки с отступом сразу после него;
  2) классифицируем пункты: PART … / CHAPTER … / «IX. Title» / просто название;
  3) ищем каждый пункт в тексте по порядку (номер и/или название в 1–3 соседних строках);
  4) текст между найденными заголовками — единица; абзацы — блоки между пустыми строками.
Книги без оглавления (отдельные рассказы) считаются одной единицей. Рассказ, уже встреченный в сборнике,
повторно не добавляется (дубль).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from src.common import get_logger

log = get_logger("book_parser")
ROMAN = r"[IVXLC]+"
NUM = rf"(?:{ROMAN}|\d+)"
RE_PART = re.compile(rf"^(?:PART|Part)\s+({NUM})\b[\s.:—–-]*(.*)$")
RE_CHAPTER = re.compile(rf"^(?:CHAPTER|Chapter)\s+({NUM})\b[\s.:—–-]*(.*)$")
RE_NUMBERED = re.compile(rf"^({ROMAN})(?:\.\s+|\s{{2,}})(.+)$")     # «IX. Title» и «IX  Title»
RE_SPECIAL = re.compile(r"^(Epilogue|EPILOGUE)\.?$")


def tnorm(s: str) -> str:
    s = s.lower().replace("’", "'").replace("‘", "'").replace("_", "")
    s = re.sub(r"[\"“”'.,:;!?—–-]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", tnorm(s).replace("'", "")).strip("-")


def nice(s: str) -> str:
    """«THE ADVENTURE OF THE EMPTY HOUSE» → «The Adventure of the Empty House»."""
    s = re.sub(r"\s+", " ", s.replace("_", "")).strip().rstrip(".")
    if s.isupper():
        small = {"of", "the", "a", "an", "in", "and", "on", "at", "to", "with"}
        words = s.lower().split()
        s = " ".join(w if (i and w in small) else w[:1].upper() + w[1:] for i, w in enumerate(words))
    return s


def book_title(t: str) -> str:
    """Название из каталога PG: «His last bow» → «His Last Bow»."""
    small = {"of", "the", "a", "an", "in", "and", "on", "at", "to"}
    words = nice(t.split("\n")[0]).split()
    return " ".join(w if (i and w.lower() in small) else w[:1].upper() + w[1:] for i, w in enumerate(words))


@dataclass
class Entry:
    kind: str            # part | chapter | story
    num: str | None
    title: str
    line: int | None = None
    parent: "Entry | None" = None
    children: list = field(default_factory=list)


def find_toc(lines: list[str]) -> tuple[int, int] | None:
    for i, ln in enumerate(lines[:400]):
        if ln.strip().rstrip(".") in ("Contents", "CONTENTS"):
            j = i + 1
            entries = 0
            while j < len(lines):
                if not lines[j].strip():
                    j += 1
                    continue
                if lines[j][:1].isspace():
                    entries += 1
                    j += 1
                    continue
                break
            if entries:
                return i + 1, j
    return None


def parse_entries(lines: list[str], book_title: str) -> list[Entry]:
    out: list[Entry] = []
    part: Entry | None = None
    for ln in lines:
        t = ln.strip()
        if not t or tnorm(t) == tnorm(book_title):
            continue
        t = re.sub(r"\s{2,}\d+$", "", t)                  # номер страницы в оглавлении
        if m := RE_PART.match(t):
            part = Entry("part", m.group(1), nice(m.group(2)))
            out.append(part)
        elif m := RE_CHAPTER.match(t):
            e = Entry("chapter", m.group(1), nice(m.group(2)), parent=part)
            (part.children if part else out).append(e)
        elif RE_SPECIAL.match(t):
            e = Entry("chapter", None, nice(t), parent=part)
            (part.children if part else out).append(e)
            part = None
        elif m := RE_NUMBERED.match(t):
            out.append(Entry("story", m.group(1), nice(m.group(2))))
        else:
            out.append(Entry("story", None, nice(t)))
    return out


def _flat(entries: list[Entry]) -> list[Entry]:
    res = []
    for e in entries:
        res.append(e)
        res += e.children
    return res


def _match(lines: list[str], i: int, e: Entry) -> int:
    """Сколько строк занимает заголовок пункта e, начиная со строки i (0 — не совпало)."""
    t = lines[i].strip()
    if not t:
        return 0
    nxt = [k for k in range(i + 1, min(i + 6, len(lines))) if lines[k].strip()][:2]

    def next_is_title():
        return bool(nxt) and e.title and tnorm(lines[nxt[0]]) == tnorm(e.title)

    if e.kind == "part":
        m = RE_PART.match(t)
        if m and m.group(1).upper() == (e.num or "").upper():
            return (nxt[0] - i + 1) if next_is_title() else 1
        return 0
    if e.kind == "chapter" and e.num:
        m = RE_CHAPTER.match(t)
        if m and m.group(1).upper() == e.num.upper():
            if m.group(2) and tnorm(m.group(2)) != tnorm(e.title) and e.title:
                return 0
            return (nxt[0] - i + 1) if next_is_title() else 1
        return 0
    # рассказ или «Epilogue»: «IX. TITLE», «TITLE», «I» + «TITLE»
    if tnorm(t) == tnorm(e.title) or (e.num and tnorm(t) == tnorm(f"{e.num}. {e.title}")):
        return 1
    if re.fullmatch(rf"{ROMAN}\.?", t) and next_is_title():
        return nxt[0] - i + 1
    return 0


def paragraphs(block: list[str]) -> list[str]:
    paras, cur = [], []
    for ln in block + [""]:
        if ln.strip():
            cur.append(ln.strip())
        elif cur:
            p = re.sub(r"\s+", " ", " ".join(cur)).replace("_", "")
            cur = []
            if re.fullmatch(rf"{NUM}\.?", p) or re.fullmatch(r"[*\s.]+", p):
                continue                                    # «II.», «* * *» — разметка, не текст
            if re.match(r"(Produced by|E-text prepared by|Transcriber)", p):
                continue                                    # служебные строки оцифровщиков
            if len(p.split()) < 15 and not re.search(r"[.!?\"”’'’:;,—)]$", p):
                continue                                    # внутренние подзаголовки: «1. The Tiger of San Pedro»
            paras.append(p)
    return paras


def strip_tail(lines: list[str]) -> list[str]:
    """Обрезаем «THE END» и всё, что после (в издании 1927 г. за ним идёт реклама издательства)."""
    for i in range(len(lines) - 1, max(-1, len(lines) - 4000), -1):
        if re.fullmatch(r"\s*THE END\.?\s*", lines[i]):
            return lines[:i]
    for i, ln in enumerate(lines):
        if re.match(r"\s*Printed in Great Britain", ln):      # выходные данные + реклама в издании 1927 г.
            return lines[:i]
    return lines


def split_book(book: dict) -> list[dict]:
    """Книга (из books.jsonl) → список единиц {unit, story, title, section, paragraphs, ...}."""
    lines = book["text"].split("\n")
    btitle = book_title(book["title"])
    bslug = slug(btitle)
    toc = find_toc(lines)
    base = {"book": str(book["gutenberg_id"]), "book_title": btitle, "url": book["url"], "source": book["source"],
            "gutenberg_id": book["gutenberg_id"], "updated_at": book.get("updated_at"), "lang": book.get("language")}
    if not toc:
        body = strip_tail(lines)
        return [{**base, "unit": bslug, "story": bslug, "title": btitle, "section": [btitle],
                 "paragraphs": paragraphs(body), "kind": "story", "document_id": f"{base['book']}:{bslug}"}]
    entries = parse_entries(lines[toc[0]:toc[1]], btitle)
    flat = _flat(entries)
    novel = any(e.kind == "chapter" for e in flat)
    i = toc[1]
    for e in flat:                                              # ищем заголовки по порядку
        j = i
        while j < len(lines):
            n = _match(lines, j, e)
            if n:
                e.line, i = j, j + n
                e.span = n
                break
            j += 1
        if e.line is None:
            log.warning("«%s»: пункт оглавления «%s %s» не найден в тексте", btitle, e.num or "", e.title)
    found = [e for e in flat if e.line is not None]
    ends = {id(e): (found[k + 1].line if k + 1 < len(found) else len(lines)) for k, e in enumerate(found)}
    units = []
    for e in found:
        if novel and e.kind == "part" and e.children:
            continue                                            # часть — только контейнер глав
        block = lines[e.line + e.span: ends[id(e)]]
        if e is found[-1]:
            block = strip_tail(block)
        if novel:
            part = e.parent
            ch_title = (f"Chapter {e.num}" + (f". {e.title}" if e.title else "")) if e.num else e.title
            section = [btitle] + ([f"Part {part.num}" + (f". {part.title}" if part.title else "")] if part else []) \
                + [ch_title]
            key = f"{bslug}/" + (f"part-{part.num.lower()}-" if part else "") + slug(ch_title)
            units.append({**base, "unit": key, "story": bslug, "title": ch_title, "section": section,
                          "paragraphs": paragraphs(block), "kind": "chapter"})
        else:
            units.append({**base, "unit": slug(e.title), "story": slug(e.title), "title": e.title,
                          "section": [btitle, e.title], "paragraphs": paragraphs(block), "kind": "story"})
    for u in units:
        u["document_id"] = f"{u['book']}:{u['unit']}"
    return [u for u in units if u["paragraphs"]]


def split_corpus(books: list[dict]) -> tuple[list[dict], list[dict]]:
    """Все книги → единицы; повторяющиеся рассказы (отдельное издание рассказа из сборника) отбрасываются."""
    units, dups, seen_story_titles = [], [], {}
    for b in books:
        own = slug(book_title(b["title"]))
        if own in seen_story_titles:                     # отдельное издание рассказа из сборника
            dups.append({"book": b["gutenberg_id"], "title": b["title"], "duplicate_of": seen_story_titles[own]})
            continue
        b_units = split_book(b)
        stories = {u["story"] for u in b_units}
        # отдельная книга-рассказ, который уже есть в сборнике
        if len(stories) == 1 and next(iter(stories)) in seen_story_titles:
            dups.append({"book": b["gutenberg_id"], "title": b["title"],
                         "duplicate_of": seen_story_titles[next(iter(stories))]})
            continue
        for u in b_units:
            if u["kind"] == "story" and u["story"] in seen_story_titles:
                dups.append({"book": b["gutenberg_id"], "title": u["title"],
                             "duplicate_of": seen_story_titles[u["story"]]})
                continue
            units.append(u)
        for s in stories:
            seen_story_titles.setdefault(s, b["title"])
    return units, dups
