"""Графики к отчёту: python -m experiments.plots  → experiments/results/*.png (пропускает отсутствующие эксперименты)."""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from src.common import path  # noqa: E402

RES = path("experiments/results")
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, MUTED, GRID = "#2b2b2a", "#6b6a64", "#e6e5e0"

plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
                     "figure.dpi": 150, "savefig.bbox": "tight"})


def load(name):
    p = RES / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def ci(s):
    lo, hi = (float(x) for x in s.split("–"))
    return lo, hi


def hbar_with_ci(labels, vals, cis, title, xlabel, fname, xlim=(0.5, 1.0), highlight=None):
    fig, ax = plt.subplots(figsize=(7.2, 0.42 * len(labels) + 1.2))
    y = np.arange(len(labels))[::-1]
    colors = [ORANGE if highlight and highlight(lbl) else BLUE for lbl in labels]
    ax.barh(y, [v - xlim[0] for v in vals], left=xlim[0], height=0.62, color=colors, edgecolor="white", linewidth=2)
    for yi, v, (lo, hi) in zip(y, vals, cis):
        ax.plot([lo, hi], [yi, yi], color=INK, lw=1.2)
        ax.text(hi + 0.005, yi, f"{v:.3f}", va="center", color=INK, fontsize=9)
    ax.set_yticks(y, labels)
    ax.set_xlim(xlim[0], xlim[1] + 0.06)
    ax.set_xlabel(xlabel)
    ax.set_title(title, loc="left", color=INK, fontsize=11)
    ax.grid(axis="y", visible=False)
    fig.savefig(RES / fname)
    plt.close(fig)
    print("→", fname)


def plot_chunking():
    d = load("chunking")
    if not d:
        return
    rows = d["rows"]
    hbar_with_ci([r[1] for r in rows], [r[6] for r in rows], [ci(r[7]) for r in rows],
                 "Chunking: MRR и 95% доверительный интервал", "MRR (выше — лучше)", "chunking_mrr.png",
                 xlim=(0.0, 1.0),
                 highlight=lambda s: s == "structure ≤200")


def plot_hybrid():
    d = load("hybrid")
    if not d:
        return
    rows = [r for r in d["rows"] if r[0] == "structure ≤200"]
    hbar_with_ci([r[1] for r in rows], [r[6] for r in rows], [ci(r[7]) for r in rows],
                 "Поиск на structure ≤200: dense / BM25 / гибрид", "MRR", "hybrid_mrr.png", xlim=(0.0, 1.0),
                 highlight=lambda s: s == "hybrid α=0.5")


def plot_filters():
    d = load("filters")
    if not d:
        return
    top1 = d["data"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.6))
    rng = np.random.default_rng(0)
    for i, (k, col, lbl) in enumerate((("answerable", BLUE, "есть ответ"), ("unanswerable", ORANGE, "нет ответа"))):
        xs = np.array(top1[k])
        a1.scatter(xs, i + rng.uniform(-0.15, 0.15, len(xs)), s=36, color=col, edgecolor="white", linewidth=1.5,
                   zorder=3)
    a1.set_yticks([0, 1], ["есть ответ", "нет ответа"])
    a1.set_xlabel("максимальный cosine среди top-20")
    a1.set_title("Лучший cosine: распределения перекрываются", loc="left", color=INK, fontsize=11)
    a1.grid(axis="y", visible=False)
    rows = [r for r in d["rows"] if r[0] != "нет"]
    thr = [r[0] for r in rows]
    a2.plot(thr, [r[2] for r in rows], color=BLUE, lw=2, marker="o", ms=5, label="ложные отказы (есть ответ)")
    a2.plot(thr, [r[3] for r in rows], color=ORANGE, lw=2, marker="o", ms=5, label="верные отказы (нет ответа)")
    a2.legend(frameon=False, loc="upper left", fontsize=8)
    a2.set_ylim(-0.03, 1.05)
    a2.set_xlabel("порог cosine")
    a2.set_ylabel("доля вопросов")
    a2.set_title("Цена порога", loc="left", color=INK, fontsize=11)
    fig.tight_layout()
    fig.savefig(RES / "filters_threshold.png")
    plt.close(fig)
    print("→ filters_threshold.png")


def plot_reranker():
    d = load("reranker")
    if not d:
        return
    rows = d["rows"]
    hbar_with_ci([r[0] for r in rows], [r[3] for r in rows], [ci(r[4]) for r in rows],
                 "Reranker: MRR кандидатов после пересортировки", "MRR", "reranker_mrr.png", xlim=(0.0, 1.0),
                 highlight=lambda s: s.startswith("без"))


def adjusted(name):
    """Оценка судьи, где ложный отказ на вопросе с ответом = 1, выдуманный ответ на вопрос без ответа = 1.
    Судья (qwen2.5:7b) ставит 5 любому отказу — без поправки строгие промпты выглядят лучше, чем есть."""
    p = RES / f"{name}_answers.jsonl"
    if not p.exists():
        return float("nan")
    rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    vals = [(1.0 if r["refused"] else r["correctness"]) if r["type"] != "unanswerable"
            else (r["correctness"] if r["refused"] else 1.0) for r in rows]
    vals = [v for v in vals if v == v]
    return sum(vals) / len(vals) if vals else float("nan")


def plot_generation():
    d = load("generation")
    if not d:
        return
    rows = d["rows"]
    labels = [f"{r[0]}\n{r[1]}, {r[2]}" for r in rows]
    x = np.arange(len(rows))
    series = [("FactCov", [r[3] for r in rows], BLUE),
              ("Верные отказы", [r[5] for r in rows], ORANGE),
              ("1 − ложные отказы", [1 - r[4] for r in rows], AQUA)]
    adj = [adjusted(f"generation_{r[0].replace(':', '-')}_{r[1]}_{r[2]}") for r in rows]
    if all(a == a for a in adj):
        series.append(("Судья (с поправкой) / 5", [a / 5 for a in adj], "#8a63d2"))
    w = 0.8 / len(series)
    fig, ax = plt.subplots(figsize=(max(7.5, 1.6 * len(rows)), 4))
    for i, (name, vals, color) in enumerate(series):
        ax.bar(x + (i - (len(series) - 1) / 2) * w, vals, w * 0.92, color=color, label=name, edgecolor="white",
               linewidth=1.5)
    ax.set_xticks(x, labels, fontsize=8)
    ax.set_ylim(0, 1.05)
    ax.legend(frameon=False, ncol=len(series), loc="upper left", bbox_to_anchor=(0, 1.13), fontsize=8)
    ax.grid(axis="x", visible=False)
    ax.set_title("Генерация: выше — лучше", loc="left", color=INK, fontsize=11, pad=24)
    fig.savefig(RES / "generation.png")
    plt.close(fig)
    print("→ generation.png")


if __name__ == "__main__":
    for f in (plot_chunking, plot_hybrid, plot_filters, plot_reranker, plot_generation):
        f()
