"""LLM-бэкенды. Задание требует открытую модель (Llama / Qwen / Mistral / Gemma); запускать её можно по-разному:

  ollama     — локально через Ollama (HTTP API на localhost:11434) — вариант по умолчанию;
  openai     — любой OpenAI-совместимый сервер с открытыми моделями: llama.cpp server, vLLM, LM Studio,
               Groq/Together/OpenRouter (base_url + ключ в переменной окружения);
  extractive — без LLM: «ответ» = лучший фрагмент; нижняя граница качества и режим для отладки.
"""
from __future__ import annotations

import os
import re
import time

import requests

from src.common import get_logger
from src.generation.prompts import REFUSAL

log = get_logger("llm")


class LLM:
    def __init__(self, cfg: dict, model: str | None = None, backend: str | None = None):
        g = cfg["generation"]
        self.backend = backend or g["backend"]
        self.model = model or g["model"]
        self.base_url = g.get("base_url", "http://localhost:11434").rstrip("/")
        self.temperature = g.get("temperature", 0.1)
        self.max_tokens = g.get("max_tokens", 600)
        self.timeout = g.get("timeout", 300)
        self.api_key = os.environ.get(g.get("api_key_env", "OPENAI_API_KEY"), "")

    def check(self) -> None:
        if self.backend != "ollama":
            return
        try:
            tags = requests.get(f"{self.base_url}/api/tags", timeout=5).json()
        except requests.RequestException as e:
            raise RuntimeError(f"Ollama не отвечает на {self.base_url} — запустите `ollama serve`") from e
        names = {m["name"] for m in tags.get("models", [])}
        if self.model not in names and f"{self.model}:latest" not in names:
            raise RuntimeError(f"модели {self.model} нет в Ollama — выполните: ollama pull {self.model}")

    def chat(self, messages: list[dict], temperature: float | None = None, json_mode: bool = False) -> str:
        t = self.temperature if temperature is None else temperature
        for attempt in range(3):
            try:
                if self.backend == "ollama":
                    body = {"model": self.model, "messages": messages, "stream": False,
                            "options": {"temperature": t, "num_predict": self.max_tokens, "num_ctx": 8192}}
                    if json_mode:
                        body["format"] = "json"
                    r = requests.post(f"{self.base_url}/api/chat", json=body, timeout=self.timeout)
                    r.raise_for_status()
                    return r.json()["message"]["content"].strip()
                if self.backend == "openai":
                    body = {"model": self.model, "messages": messages, "temperature": t, "max_tokens": self.max_tokens}
                    if json_mode:
                        body["response_format"] = {"type": "json_object"}
                    r = requests.post(f"{self.base_url}/chat/completions", json=body, timeout=self.timeout,
                                      headers={"Authorization": f"Bearer {self.api_key}"})
                    r.raise_for_status()
                    return r.json()["choices"][0]["message"]["content"].strip()
                raise ValueError(f"backend {self.backend} не поддерживает chat()")
            except requests.RequestException as e:
                log.warning("LLM: ошибка (%s), повтор %d/3", e, attempt + 1)
                time.sleep(2 * (attempt + 1))
        raise RuntimeError("LLM недоступна")


def is_refusal(answer: str) -> bool:
    a = answer.lower()
    if any(r.lower()[:40] in a for r in REFUSAL.values()):
        return True
    # перефразированный отказ засчитываем только для коротких ответов (длинный ответ = частичный ответ)
    return len(a) < 400 and bool(re.search(
        r"нет (информации|сведений|ответа)|не содерж|не (указан|упомина|приводит)|недостаточно информации|"
        r"do(es)? not (contain|mention|say|provide)|no (information|mention)|not (mentioned|stated|specified)|"
        r"cannot (be )?(answer|determine)", a))


def cited(answer: str, n: int) -> list[int]:
    """Номера фрагментов [k], на которые сослалась модель."""
    nums = {int(x) for x in re.findall(r"\[(\d{1,2})\]", answer)}
    return sorted(x for x in nums if 1 <= x <= n)
