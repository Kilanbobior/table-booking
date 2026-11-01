"""Векторное хранилище: Qdrant в локальном режиме (файлы на диске, без сервера и Docker).

Эмбеддинги кэшируются в data/index/emb_*.npy по хэшу текстов чанков: повторная индексация
и эксперименты не пересчитывают векторы, пока не изменились чанки или модель.
"""
from __future__ import annotations

import atexit

import numpy as np

from src.common import get_logger, path, sha256
from src.embeddings.encoder import Encoder
from src.preprocessing.pipeline import chunks_path, get_chunks

log = get_logger("index")
_CLIENTS: dict[str, object] = {}
_ENCODERS: dict[str, Encoder] = {}


def get_encoder(cfg: dict, key: str | None = None) -> Encoder:
    key = key or cfg["embeddings"]["model"]
    if key not in _ENCODERS:
        _ENCODERS[key] = Encoder(cfg, key)
    return _ENCODERS[key]


def _close_all():
    for c in _CLIENTS.values():
        try:
            c.close()
        except Exception:  # noqa: BLE001
            pass
    _CLIENTS.clear()


atexit.register(_close_all)


def _qdrant(p: str):
    from qdrant_client import QdrantClient
    if p not in _CLIENTS:                     # локальный Qdrant допускает один клиент на папку
        _CLIENTS[p] = QdrantClient(path=p)
    return _CLIENTS[p]


class ChunkIndex:
    def __init__(self, cfg: dict, rebuild: bool = False):
        self.cfg = cfg
        self.chunks = get_chunks(cfg)
        self.encoder = get_encoder(cfg)
        self.dim = self.encoder.dim
        texts = [c["text"] for c in self.chunks]
        fp = sha256(self.encoder.key + "\n" + "\n".join(texts))[:12]
        self.collection = f"{chunks_path(cfg).stem}__{self.encoder.key}__{fp}"
        cache = path("data/index") / f"emb_{self.collection}.npy"
        if cache.exists() and not rebuild:
            self.vectors = np.load(cache)
        else:
            log.info("векторизация %d чанков моделью %s…", len(texts), self.encoder.key)
            self.vectors = self.encoder.encode_passages(texts)
            cache.parent.mkdir(parents=True, exist_ok=True)
            np.save(cache, self.vectors)
        self.backend = cfg["vector_store"]["backend"]
        if self.backend == "qdrant":
            self._init_qdrant(rebuild)

    def _init_qdrant(self, rebuild: bool):
        from qdrant_client import models
        client = _qdrant(str(path(self.cfg["vector_store"]["path"])))
        exists = client.collection_exists(self.collection)
        if exists and not rebuild and client.count(self.collection).count != len(self.chunks):
            log.warning("Qdrant: коллекция %s неполная — пересоздаю", self.collection)
            rebuild = True
        if exists and rebuild:
            client.delete_collection(self.collection)
            exists = False
        if not exists:
            points = [models.PointStruct(id=i, vector=v.tolist(),
                                         payload={"chunk_id": c["chunk_id"], "units": c["units"],
                                                  "stories": c["stories"], "book": c.get("book")})
                      for i, (c, v) in enumerate(zip(self.chunks, self.vectors))]
            client.create_collection(self.collection, vectors_config=models.VectorParams(
                size=self.dim, distance=models.Distance.COSINE))
            client.upsert(self.collection, points=points)
            log.info("Qdrant: коллекция %s, %d точек", self.collection, len(self.chunks))
        self.client = client

    def search(self, qvec: np.ndarray, k: int, flt: dict | None = None) -> list[tuple[int, float]]:
        """→ [(индекс чанка, cosine)]. flt — фильтр по метаданным, напр. {"book": "1661"}."""
        if self.backend == "qdrant":
            from qdrant_client import models
            qf = None
            if flt:
                qf = models.Filter(must=[models.FieldCondition(key=k_, match=models.MatchValue(value=v))
                                         for k_, v in flt.items()])
            res = self.client.query_points(self.collection, query=qvec.tolist(), limit=k, query_filter=qf).points
            return [(p.id, float(p.score)) for p in res]
        scores = self.vectors @ qvec
        if flt:
            for key, val in flt.items():
                mask = np.array([val in c.get(key, []) if isinstance(c.get(key), list) else c.get(key) == val
                                 for c in self.chunks])
                scores = np.where(mask, scores, -np.inf)
        top = np.argsort(-scores)[:k]
        return [(int(i), float(scores[i])) for i in top if np.isfinite(scores[i])]
