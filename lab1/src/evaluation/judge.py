"""LLM-as-a-Judge: вторая (по возможности более сильная) модель оценивает ответ по контексту и эталону.

Лексическая FactCov недооценивает перефразы («четыре года» vs «4-летний срок»), а судья — нет;
поэтому в отчёте смотрим обе метрики.
"""
from __future__ import annotations

import json
import re

from src.generation.llm import LLM

JUDGE_PROMPT = """You are grading answers of a question-answering system over the Sherlock Holmes stories.
You get: the question, a reference answer, the passages the system saw, and the system's answer
(the answer may be in Russian or English — judge the meaning, not the language).

Score from 1 to 5:
- faithfulness: is everything in the answer supported by the passages (5 — fully supported, 1 — made up);
- correctness: does the answer match the reference in meaning (5 — fully, 1 — wrong or off-topic).
If the reference says the books do not contain the answer, the correct behaviour is a refusal: refusal = 5,
any invented answer = 1 for both scores.

Return ONLY JSON: {"faithfulness": <1-5>, "correctness": <1-5>, "comment": "<short>"}"""


class Judge:
    def __init__(self, cfg: dict, model: str | None = None):
        self.llm = LLM(cfg, model=model or cfg["evaluation"]["judge_model"])
        self.llm.max_tokens = 200

    def score(self, question: str, reference: str, context: str, answer: str) -> dict:
        user = (f"QUESTION: {question}\n\nREFERENCE: {reference}\n\nPASSAGES:\n{context[:8000]}\n\n"
                f"SYSTEM ANSWER: {answer}")
        raw = self.llm.chat([{"role": "system", "content": JUDGE_PROMPT}, {"role": "user", "content": user}],
                            temperature=0.0, json_mode=True)
        try:
            m = re.search(r"\{.*\}", raw, re.S)
            d = json.loads(m.group(0) if m else raw)
            return {"faithfulness": float(d["faithfulness"]), "correctness": float(d["correctness"]),
                    "judge_comment": str(d.get("comment", ""))[:200]}
        except (ValueError, KeyError, TypeError, AttributeError):
            return {"faithfulness": float("nan"), "correctness": float("nan"), "judge_comment": f"parse error: {raw[:100]}"}
