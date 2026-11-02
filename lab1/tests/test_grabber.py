import gzip
import io

from src.common import read_json, read_jsonl
from src.grabber.gutenberg import GutenbergGrabber, norm_title, strip_boilerplate
from tests.conftest import FIXTURES

CATALOG = """Text#,Type,Issued,Title,Language,Authors,Subjects,LoCC,Bookshelves
1,Text,1999-03-01,The Test Adventures,en,"Doyle, Arthur Conan, 1859-1930","Holmes, Sherlock (Fictitious character) -- Fiction",PR,
5,Text,2015-02-20,"Test Adventures
Illustrated",en,"Doyle, Arthur Conan, 1859-1930","Holmes, Sherlock (Fictitious character) -- Fiction",PR,
2,Text,1995-04-01,A Test in Scarlet,en,"Doyle, Arthur Conan, 1859-1930","Holmes, Sherlock (Fictitious character) -- Fiction",PR,
3,Sound,2005-08-01,A Test in Scarlet,en,"Doyle, Arthur Conan, 1859-1930","Holmes, Sherlock (Fictitious character) -- Fiction",PR,
4,Text,2002-04-01,A Pastiche,en,"Bangs, John Kendrick","Holmes, Sherlock (Fictitious character) -- Fiction",PS,
6,Text,2010-01-11,De Agra-Schat,nl,"Doyle, Arthur Conan, 1859-1930","Holmes, Sherlock (Fictitious character) -- Fiction",PR,
"""


class FakeResp:
    def __init__(self, status, content=b"", headers=None):
        self.status_code, self.content, self.headers = status, content, headers or {}


def fake_site(texts):
    """Каталог + зеркало: 404 на cache-путь, файл — по классической раскладке."""
    def get(url, timeout=None):
        if url.endswith("pg_catalog.csv.gz"):
            return FakeResp(200, gzip.compress(CATALOG.encode()))
        for gid, txt in texts.items():
            if url.endswith(f"/{gid}/{gid}-0.txt"):
                return FakeResp(200, txt.encode(), {"Last-Modified": "Mon, 01 Jan 2024 00:00:00 GMT"})
        return FakeResp(404)
    return get


def test_strip_boilerplate_and_title_norm():
    t = strip_boilerplate((FIXTURES / "collection.txt").read_text(encoding="utf-8"))
    assert t.startswith("The Test Adventures") and "License text" not in t and "*** END" not in t
    assert norm_title('"Adventures of Sherlock Holmes\nIllustrated"') == norm_title("The Adventures of Sherlock Holmes")


def test_select_filters_and_dedups(cfg):
    g = GutenbergGrabber(cfg)
    g.g["preferred_ids"] = [1, 2]
    rows = list(__import__("csv").DictReader(io.StringIO(CATALOG)))
    chosen, skipped = g.select(rows)
    assert [r["Text#"] for r in chosen] == ["1", "2"]           # не Sound, не другой автор, не другой язык
    assert [s["id"] for s in skipped] == ["5"]                  # иллюстрированная редакция того же названия


def test_run_new_unchanged_changed_deleted(cfg, monkeypatch):
    texts = {gid: (FIXTURES / f).read_text(encoding="utf-8") for gid, f in (("1", "collection.txt"), ("2", "novel.txt"))}
    g = GutenbergGrabber(cfg)
    monkeypatch.setattr(g.s, "get", fake_site(texts))
    r1 = g.run()
    assert r1.counts["new"] == 2 and not r1.errors and r1.counts["skipped_editions"] == 1
    books = read_jsonl(g.raw_dir / "books.jsonl")
    assert {b["document_id"] for b in books} == {"gutenberg:1", "gutenberg:2"}
    for key in ("url", "title", "authors", "download_url", "content_hash", "updated_at", "raw_file"):
        assert books[0][key]
    assert (g.raw_dir / "books" / "pg1.txt").exists()

    r2 = g.run()                                                 # каталог из кэша, тексты те же
    assert r2.counts["unchanged"] == 2

    texts["1"] = texts["1"].replace("Wonderful!", "Excellent!")  # PG исправил книгу
    monkeypatch.setattr(g.s, "get", fake_site(texts))
    r3 = g.run()
    assert r3.changed == {"changed": ["gutenberg:1"]}
    assert len(read_json(g.manifest_path)["runs"]) == 3


def test_offline_uses_saved_copies(cfg, monkeypatch):
    texts = {"1": (FIXTURES / "collection.txt").read_text(encoding="utf-8"),
             "2": (FIXTURES / "novel.txt").read_text(encoding="utf-8")}
    g = GutenbergGrabber(cfg)
    monkeypatch.setattr(g.s, "get", fake_site(texts))
    g.run()

    def no_net(*a, **k):
        raise __import__("requests").ConnectionError("нет сети")
    monkeypatch.setattr(g.s, "get", no_net)
    rep = g.run()
    assert {b["mode"] for b in rep.selected} == {"cache"} and rep.counts["unchanged"] == 2
