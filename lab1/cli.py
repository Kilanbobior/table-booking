"""CLI RAG-системы по книгам о Шерлоке Холмсе (Project Gutenberg).

  python cli.py grab [--offline]             # каталог PG → отбор книг → зеркало → data/raw, manifest
  python cli.py preprocess                   # очистка + chunking
  python cli.py index                        # эмбеддинги → Qdrant
  python cli.py ask "Who is Irene Adler?" [--debug]
  python cli.py chat
  python cli.py eval [--judge]               # прогон набора вопросов
Любой параметр конфига: --set retrieval.top_k=10 --set reranker.enabled=false
"""
from __future__ import annotations

import argparse
import json
import sys

from src.common import load_config, parse_overrides


def main(argv=None):
    ap = argparse.ArgumentParser(description="RAG по книгам о Шерлоке Холмсе")
    ap.add_argument("--config", default=None, help="дополнительный yaml поверх configs/default.yaml")
    ap.add_argument("--set", action="append", default=[], help="переопределение, напр. retrieval.top_k=10")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("grab")
    g.add_argument("--offline", action="store_true", help="не ходить в сеть, взять сохранённые копии")
    sub.add_parser("preprocess")
    sub.add_parser("index")
    a = sub.add_parser("ask")
    a.add_argument("question")
    a.add_argument("--debug", action="store_true")
    sub.add_parser("chat")
    e = sub.add_parser("eval")
    e.add_argument("--judge", action="store_true", help="LLM-as-a-Judge")
    e.add_argument("--name", default="pipeline_eval")
    e.add_argument("--limit", type=int, default=None)
    args = ap.parse_args(argv)
    cfg = load_config(args.config, parse_overrides(args.set))

    if args.cmd == "grab":
        from src.grabber.gutenberg import GutenbergGrabber
        rep = GutenbergGrabber(cfg).run(offline=args.offline)
        print(json.dumps(rep.summary(), ensure_ascii=False, indent=2))
        sys.exit(1 if rep.errors and not rep.selected else 0)
    elif args.cmd == "preprocess":
        from src.preprocessing.pipeline import build_chunks
        build_chunks(cfg)
    elif args.cmd == "index":
        from src.retrieval.index import ChunkIndex
        idx = ChunkIndex(cfg, rebuild=True)
        print(f"коллекция {idx.collection}: {len(idx.chunks)} чанков, dim={idx.dim}")
    elif args.cmd in ("ask", "chat"):
        from src.pipeline import RAGPipeline, format_answer
        pipe = RAGPipeline(cfg)
        questions = [args.question] if args.cmd == "ask" else iter(lambda: input("\n? ").strip() or "exit", "exit")
        for q in questions:
            res = pipe.answer(q)
            print(format_answer(res, debug=getattr(args, "debug", False)))
    elif args.cmd == "eval":
        from src.evaluation.runner import evaluate_pipeline
        evaluate_pipeline(cfg, name=args.name, judge=args.judge, limit=args.limit)


if __name__ == "__main__":
    main()
