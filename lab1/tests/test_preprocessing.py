from src.evaluation.metrics import fact_coverage, retrieval_metrics
from src.preprocessing.book_parser import split_book, split_corpus
from src.preprocessing.chunking import chunk_fixed, chunk_paragraph, chunk_structure
from src.preprocessing.cleaning import normalize


def test_collection_split(books):
    units = split_book(books[0])
    assert [u["title"] for u in units] == ["A Scandal in Testland", "The Red-Headed Test"]
    assert units[0]["section"] == ["The Test Adventures", "A Scandal in Testland"]
    p = units[0]["paragraphs"]
    assert p[0].startswith("To Sherlock Holmes she is always the woman")     # перенос строк склеен, _курсив_ убран
    assert "I." not in p and "II." not in p                                # номера частей рассказа — не текст
    assert not any("Printed in Great Britain" in x or "ADVENTURES" in x for x in units[1]["paragraphs"])


def test_novel_split_with_parts(books):
    units = split_book(books[1])
    assert [u["title"] for u in units] == ["Chapter I. Mr. Sherlock Holmes", "Chapter II. The Science of Deduction",
                                           "Chapter I. On the Great Alkali Plain"]
    assert units[2]["section"] == ["A Test in Scarlet", "Part II. The Country of the Saints",
                                   "Chapter I. On the Great Alkali Plain"]
    assert units[0]["story"] == units[2]["story"] == "a-test-in-scarlet"
    assert units[1]["paragraphs"] == ["We met next day and inspected the rooms at No. 221B, Baker Street."]


def test_standalone_story_is_duplicate(books):
    single = dict(books[0], gutenberg_id=9, title="The Red-Headed Test", text="Some text of the same story.")
    units, dups = split_corpus(books + [single])
    assert dups == [{"book": 9, "title": "The Red-Headed Test", "duplicate_of": "The Test Adventures"}]
    assert len(units) == 5


def test_cleaning():
    assert normalize("said he--and then") == "said he — and then"
    assert normalize("_the_ woman [Illustration: Holmes]") == "the woman"


def _units(books):
    return split_corpus(books)[0]


def test_structure_chunks_stay_inside_unit(books):
    chunks = chunk_structure(_units(books), max_words=20, add_heading=True)
    assert all(len(c.units) == 1 for c in chunks)
    assert chunks[0].text.startswith("The Test Adventures › A Scandal in Testland\n")


def test_paragraph_and_fixed(books):
    us = _units(books)
    para = chunk_paragraph(us, min_words=1000, add_heading=False)
    assert len(para) == len(us)                                  # всё склеилось в один чанк на единицу
    fixed = chunk_fixed(us, size=30, overlap=10)
    assert any(len(c.units) > 1 for c in fixed)                  # окно пересекает границы глав
    assert sum(len(c.body.split()) for c in chunk_fixed(us, size=30)) == \
        sum(len((u["title"] + " " + " ".join(u["paragraphs"])).split()) for u in us)


def test_metrics_evidence_based():
    q = {"evidence": ["swamp adder", "ventilator"], "stories": ["band"]}
    ranked = [{"body": "a snake", "units": ["x"], "stories": ["band"]},
              {"body": "It is a swamp adder!", "units": ["y"], "stories": ["band"]},
              {"body": "the Ventilator", "units": ["z"], "stories": ["other"]}]
    m = retrieval_metrics(ranked, q, ks=(1, 3))
    assert m["hit@1"] == 0 and m["mrr"] == 0.5 and m["recall@3"] == 1 and m["story_hit@1"] == 1
    assert fact_coverage("It was a Swamp Adder in the ventilator", ["swamp adder", "bell|rope"]) == 0.5
