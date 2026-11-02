import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
FIXTURES = ROOT / "tests" / "fixtures"


class FakeEncoder:
    """Детерминированные «эмбеддинги» мешком слов: тесты не скачивают моделей."""
    key, dim = "fake", 256

    def _enc(self, texts):
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for i, t in enumerate(texts):
            for w in t.lower().split():
                out[i, hash(w.strip(".,;:()“”!?")) % self.dim] += 1
        out += 1e-3
        return out / np.linalg.norm(out, axis=1, keepdims=True)

    encode_passages = encode_queries = _enc


def book(gid, title, fixture):
    from src.grabber.gutenberg import strip_boilerplate
    from src.common import sha256
    text = strip_boilerplate((FIXTURES / fixture).read_text(encoding="utf-8"))
    return {"document_id": f"gutenberg:{gid}", "gutenberg_id": gid, "title": title, "source": "Project Gutenberg",
            "url": f"https://www.gutenberg.org/ebooks/{gid}", "language": "en", "text": text,
            "content_hash": sha256(text), "raw_file": f"books/pg{gid}.txt", "n_words": len(text.split())}


@pytest.fixture
def books():
    return [book(1, "The Test Adventures", "collection.txt"), book(2, "A Test in Scarlet", "novel.txt")]


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    from src.common import load_config
    import src.retrieval.index as index
    monkeypatch.setattr(index, "get_encoder", lambda cfg, key=None: FakeEncoder())
    return load_config(None, {
        "grabber": {"raw_dir": str(tmp_path / "raw"), "delay": 0, "backoff": 0, "retries": 1, "min_documents": 1},
        "preprocessing": {"processed_dir": str(tmp_path / "processed"),
                          "chunking": {"strategy": "structure", "max_words": 40}},
        "vector_store": {"backend": "numpy"},
        "reranker": {"enabled": False},
        "generation": {"backend": "extractive"},
        "filters": {"min_score": None, "min_words": 1},
    })
