"""Конвейер предобработки: books.jsonl → разбиение на рассказы/главы → очистка → нормализация → chunking."""
from __future__ import annotations

from src.common import get_logger, path, read_jsonl, write_json, write_jsonl
from src.preprocessing.book_parser import split_corpus
from src.preprocessing.chunking import make_chunks
from src.preprocessing.cleaning import normalize

log = get_logger("preprocessing")


def load_documents(cfg: dict) -> list[dict]:
    src = path(cfg["grabber"]["raw_dir"]) / "books.jsonl"
    books = read_jsonl(src)
    if not books:
        raise FileNotFoundError(f"нет {src} — сначала запустите: python cli.py grab")
    units, dups = split_corpus(books)
    docs = []
    for u in units:
        d = dict(u)
        d["paragraphs"] = [p for p in (normalize(x) for x in d["paragraphs"]) if p]
        d["text"] = "\n".join(d["paragraphs"])
        docs.append(d)
    out = path(cfg["preprocessing"]["processed_dir"])
    write_json(out / "units.json", {"units": [{k: d[k] for k in ("document_id", "book_title", "title", "kind")}
                                              | {"words": len(d["text"].split())} for d in docs],
                                    "duplicates": dups})
    return docs


def chunks_path(cfg: dict):
    c = cfg["preprocessing"]["chunking"]
    tag = {"structure": f"structure-{c.get('max_words')}", "paragraph": f"paragraph-{c.get('min_words', 40)}",
           "fixed": f"fixed-{c.get('size')}", "overlap": f"overlap-{c.get('size')}-{c.get('overlap')}"}[c["strategy"]]
    head = "" if c.get("add_heading", True) or c["strategy"] in ("fixed", "overlap") else "-nohead"
    return path(cfg["preprocessing"]["processed_dir"]) / f"chunks_{tag}{head}.jsonl"


def build_chunks(cfg: dict) -> list[dict]:
    docs = load_documents(cfg)
    chunks = [c.to_dict() for c in make_chunks(docs, cfg)]
    out = chunks_path(cfg)
    write_jsonl(out, chunks)
    n = [c["n_words"] for c in chunks]
    log.info("%d глав/рассказов → %d чанков (%s), слов в чанке: ср. %.0f, макс. %d → %s",
             len(docs), len(chunks), cfg["preprocessing"]["chunking"]["strategy"], sum(n) / len(n), max(n), out.name)
    return chunks


def get_chunks(cfg: dict) -> list[dict]:
    rows = read_jsonl(chunks_path(cfg))
    return rows if rows else build_chunks(cfg)
