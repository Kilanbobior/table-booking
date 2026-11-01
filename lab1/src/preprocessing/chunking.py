"""Стратегии разбиения на чанки (сравниваются в эксперименте «chunking»).

Документ = структурная единица книги: рассказ (в сборниках) или глава (в повестях); у него есть абзацы.

  fixed      — весь корпус как один поток слов, окна по N слов; границы абзацев и рассказов игнорируются;
  overlap    — то же, соседние окна перекрываются на M слов;
  paragraph  — абзацы, короткие (реплики диалога) склеиваются с соседними до min_words;
  structure  — абзацы упаковываются в чанк до max_words, не пересекая границу главы/рассказа;
               в начало чанка — «путь»: «The Adventures of Sherlock Holmes › A Scandal in Bohemia».

У чанка есть список единиц (`units`), которые он покрывает, и сам текст — по ним считается релевантность.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Chunk:
    chunk_id: str
    text: str                        # то, что векторизуется (с заголовком, если add_heading)
    body: str                        # текст без заголовка — показывается LLM и пользователю
    units: list[str]                 # ключи глав/рассказов, которые покрывает чанк
    stories: list[str]               # ключи произведений (рассказ или повесть целиком)
    title: str
    section: list[str]
    meta: dict = field(default_factory=dict)

    @property
    def n_words(self) -> int:
        return len(self.body.split())

    def to_dict(self) -> dict:
        return {"chunk_id": self.chunk_id, "text": self.text, "body": self.body, "units": self.units,
                "stories": self.stories, "title": self.title, "section": self.section, "n_words": self.n_words,
                **self.meta}


def heading(doc: dict) -> str:
    return " › ".join(doc["section"] + [doc["title"]] if doc["title"] not in doc["section"] else doc["section"])


def _meta(doc: dict) -> dict:
    keys = ("url", "source", "book", "gutenberg_id", "book_title", "updated_at", "lang")
    return {k: doc.get(k) for k in keys}


def _mk(doc, cid, body, add_heading):
    return Chunk(cid, (heading(doc) + "\n" + body) if add_heading else body, body, [doc["unit"]], [doc["story"]],
                 doc["title"], doc["section"], _meta(doc))


def chunk_structure(docs: list[dict], max_words: int, add_heading: bool) -> list[Chunk]:
    chunks = []
    for d in docs:
        packs, cur, n = [], [], 0
        for p in d["paragraphs"]:
            w = len(p.split())
            if cur and n + w > max_words:
                packs.append(cur)
                cur, n = [], 0
            if w > max_words * 1.5:                 # очень длинный абзац (письмо, монолог) режем по словам
                ws = p.split()
                for i in range(0, len(ws), max_words):
                    packs.append([" ".join(ws[i:i + max_words])])
                continue
            cur.append(p)
            n += w
        if cur:
            packs.append(cur)
        chunks += [_mk(d, f"{d['document_id']}#s{i}", "\n".join(pk), add_heading) for i, pk in enumerate(packs)]
    return chunks


def chunk_paragraph(docs: list[dict], min_words: int, add_heading: bool) -> list[Chunk]:
    chunks = []
    for d in docs:
        merged: list[str] = []
        for p in d["paragraphs"]:
            if merged and len(merged[-1].split()) < min_words:
                merged[-1] += "\n" + p
            else:
                merged.append(p)
        if len(merged) > 1 and len(merged[-1].split()) < min_words:
            last = merged.pop()
            merged[-1] += "\n" + last
        chunks += [_mk(d, f"{d['document_id']}#p{i}", b, add_heading) for i, b in enumerate(merged)]
    return chunks


def chunk_fixed(docs: list[dict], size: int, overlap: int = 0) -> list[Chunk]:
    """Скользящее окно по всему корпусу. Заголовки глав входят в поток как обычный текст."""
    words: list[str] = []
    owner: list[int] = []
    for i, d in enumerate(docs):
        for w in (d["title"] + "\n" + "\n".join(d["paragraphs"])).split():
            words.append(w)
            owner.append(i)
    step = max(1, size - overlap)
    chunks = []
    for n, start in enumerate(range(0, len(words), step)):
        end = min(len(words), start + size)
        ds = [docs[i] for i in sorted(set(owner[start:end]))]
        body = " ".join(words[start:end])
        chunks.append(Chunk(f"fixed-{size}-{overlap}#{n}", body, body, [d["unit"] for d in ds],
                            sorted({d["story"] for d in ds}), " / ".join(d["title"] for d in ds[:3]),
                            ds[0]["section"], _meta(ds[0])))
        if end == len(words):
            break
    return chunks


def make_chunks(docs: list[dict], cfg: dict) -> list[Chunk]:
    c = cfg["preprocessing"]["chunking"]
    s = c["strategy"]
    if s == "structure":
        return chunk_structure(docs, c.get("max_words", 200), c.get("add_heading", True))
    if s == "paragraph":
        return chunk_paragraph(docs, c.get("min_words", 40), c.get("add_heading", True))
    if s == "fixed":
        return chunk_fixed(docs, c.get("size", 200), 0)
    if s == "overlap":
        return chunk_fixed(docs, c.get("size", 200), c.get("overlap", 50))
    raise ValueError(f"неизвестная стратегия chunking: {s}")
