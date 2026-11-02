from src.common import write_jsonl
from src.generation.llm import cited, is_refusal
from src.generation.prompts import REFUSAL, lang_of
from src.pipeline import RAGPipeline, format_answer


class FakeLLM:
    def __init__(self, reply):
        self.reply, self.calls = reply, []

    def chat(self, messages, **kw):
        self.calls.append(messages)
        return self.reply


def _pipe(cfg, books, llm):
    from src.common import path
    write_jsonl(path(cfg["grabber"]["raw_dir"]) / "books.jsonl", books)
    return RAGPipeline(cfg, llm=llm)


def test_answer_with_citations(cfg, books):
    llm = FakeLLM("They dug a tunnel to the City and Suburban Bank [1].")
    res = _pipe(cfg, books, llm).answer("What were the criminals digging toward the bank?")
    assert not res.refused and res.cited_ok
    assert res.sources[0]["section"] == ["The Test Adventures", "The Red-Headed Test"]
    prompt = llm.calls[0]
    assert "CONTEXT:" in prompt[1]["content"] and "English" in prompt[0]["content"]
    assert "Источники:" in format_answer(res)


def test_russian_question_gets_russian_instructions(cfg, books):
    llm = FakeLLM("Они рыли подкоп к банку [1].")
    _pipe(cfg, books, llm).answer("Куда рыли подкоп преступники?")
    assert "Russian" in llm.calls[0][0]["content"] and REFUSAL["ru"] in llm.calls[0][0]["content"]


def test_refusal_hides_sources(cfg, books):
    res = _pipe(cfg, books, FakeLLM(REFUSAL["en"])).answer("What is Holmes's phone number?")
    assert res.refused and res.sources == []


def test_empty_context_skips_llm(cfg, books):
    cfg["filters"]["min_score"] = 0.99
    llm = FakeLLM("не должно вызываться")
    res = _pipe(cfg, books, llm).answer("What is the population of London?")
    assert res.refused and llm.calls == [] and res.answer == REFUSAL["en"]


def test_refusal_citation_language_helpers():
    assert is_refusal(REFUSAL["en"]) and is_refusal(REFUSAL["ru"])
    assert is_refusal("The passages do not mention his mother.")
    assert not is_refusal("Holmes lived at 221B Baker Street [1]. " * 15)
    assert cited("see [2] and [1][7]", 5) == [1, 2]
    assert lang_of("Who is Irene Adler?") == "en" and lang_of("Кто такая Ирен Адлер?") == "ru"


def test_qdrant_backend_matches_numpy(cfg, books, tmp_path):
    """Qdrant (локальный режим) и numpy должны находить одно и то же."""
    from src.common import path
    from src.retrieval.retriever import Retriever
    write_jsonl(path(cfg["grabber"]["raw_dir"]) / "books.jsonl", books)
    cfg["retrieval"]["mode"] = "dense"
    q = "Who dug a tunnel to the bank?"
    by_numpy = [h.chunk["chunk_id"] for h in Retriever(cfg).retrieve(q, 3)]
    cfg["vector_store"] = {"backend": "qdrant", "path": str(tmp_path / "qdrant")}
    by_qdrant = [h.chunk["chunk_id"] for h in Retriever(cfg).retrieve(q, 3)]
    assert by_qdrant == by_numpy and len(by_qdrant) == 3
