"""Эмбеддинги: единый интерфейс над sentence-transformers и ONNX Runtime.

Модели e5 обучены с префиксами «query: » / «passage: » — без них качество падает,
поэтому префиксы хранятся в configs/models.yaml и подставляются автоматически.
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np

from src.common import get_logger

log = get_logger("embeddings")


class Encoder:
    def __init__(self, cfg: dict, model_key: str | None = None):
        self.key = model_key or cfg["embeddings"]["model"]
        self.spec = cfg["models"]["embeddings"][self.key]
        self.batch_size = cfg["embeddings"].get("batch_size", 32)
        self.dim = self.spec["dim"]
        self.backend = self.spec["backend"]
        device = cfg["embeddings"].get("device", "auto")
        if self.backend == "sentence-transformers":
            from sentence_transformers import SentenceTransformer
            if device == "auto":
                import torch
                device = "cuda" if torch.cuda.is_available() else "cpu"
            self.model = SentenceTransformer(self.spec["name"], device=device)
            self.model.max_seq_length = self.spec.get("max_length", 512)
            log.info("embeddings: %s (%s, %s)", self.spec["name"], self.backend, device)
        elif self.backend == "onnx":
            self._init_onnx()
        else:
            raise ValueError(f"неизвестный backend эмбеддингов: {self.backend}")

    def _init_onnx(self):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        root = Path(os.environ.get("RAG_ONNX_DIR", "models")) / self.spec["path"]
        onnx_file = next((root / n for n in ("model.onnx", "model_quantized.onnx") if (root / n).exists()), None)
        if onnx_file is None:
            raise FileNotFoundError(f"нет model.onnx в {root} (задайте RAG_ONNX_DIR)")
        self.tok = Tokenizer.from_file(str(root / "tokenizer.json"))
        self.tok.enable_truncation(self.spec.get("max_length", 512))
        self.tok.enable_padding()
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = os.cpu_count() or 2
        self.sess = ort.InferenceSession(str(onnx_file), opts, providers=["CPUExecutionProvider"])
        self.inputs = {i.name for i in self.sess.get_inputs()}
        log.info("embeddings: %s (onnx, %s)", self.key, onnx_file.name)

    def _onnx_encode(self, texts: list[str]) -> np.ndarray:
        out = []
        # сортировка по длине → меньше паддинга
        order = np.argsort([len(t) for t in texts])
        for i in range(0, len(texts), self.batch_size):
            batch = [texts[j] for j in order[i:i + self.batch_size]]
            enc = self.tok.encode_batch(batch)
            ids = np.array([e.ids for e in enc], dtype=np.int64)
            mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
            feed = {"input_ids": ids, "attention_mask": mask}
            if "token_type_ids" in self.inputs:
                feed["token_type_ids"] = np.zeros_like(ids)
            hidden = self.sess.run(None, feed)[0]
            if self.spec.get("pooling", "mean") == "cls":
                emb = hidden[:, 0]                                         # CLS-pooling (семейство BGE)
            else:
                m = mask[..., None].astype(np.float32)
                emb = (hidden * m).sum(1) / np.clip(m.sum(1), 1e-9, None)  # mean pooling (e5, MiniLM)
            out.append(emb)
        emb = np.concatenate(out)
        res = np.empty_like(emb)
        res[order] = emb
        return res

    def _encode(self, texts: list[str]) -> np.ndarray:
        if self.backend == "onnx":
            emb = self._onnx_encode(texts)
        else:
            emb = self.model.encode(texts, batch_size=self.batch_size, show_progress_bar=len(texts) > 200,
                                    convert_to_numpy=True, normalize_embeddings=False)
        emb = emb.astype(np.float32)
        return emb / np.clip(np.linalg.norm(emb, axis=1, keepdims=True), 1e-12, None)

    def encode_passages(self, texts: list[str]) -> np.ndarray:
        return self._encode([self.spec.get("passage_prefix", "") + t for t in texts])

    def encode_queries(self, texts: list[str]) -> np.ndarray:
        return self._encode([self.spec.get("query_prefix", "") + t for t in texts])
