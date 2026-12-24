"""Compare the three searches on the 35 open questions. The hidden file is never read here."""
import json
import os
import sys
from pathlib import Path

import numpy as np
from fastembed import TextEmbedding

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from app.search import Keywords, both, pick, ranked  # noqa: E402
from build_index import MODEL, embedding_text  # noqa: E402

DATA = ROOT / "data"
CUTS = (1, 3, 5, 10)


def in_picked(question, order, pieces):
    labels = [p["label"] for p in pieces]
    return set(question["must_find"]) <= {labels[i] for i in pick(order, labels)}


def rank_needed(question, order, pieces):
    """Place where the last needed article first shows up. A two-article question needs both."""
    labels = [pieces[i]["label"] for i in order]
    return max(labels.index(label) + 1 for label in question["must_find"])


if __name__ == "__main__":
    pieces = json.loads((DATA / "pieces.json").read_text(encoding="utf-8"))
    vectors = np.load(DATA / "embeddings.npy")
    questions = [q for q in json.loads((DATA / "questions_open.json").read_text(encoding="utf-8")) if q["must_find"]]
    keywords = Keywords([embedding_text(p) for p in pieces])
    model = TextEmbedding(MODEL, cache_dir=os.getenv("MODEL_DIR"))
    places = {"keyword": [], "meaning": [], "both": []}
    picked = {}
    for q, vector in zip(questions, model.embed([q["question"] for q in questions])):
        by_word, by_meaning = ranked(keywords.scores(q["question"])), ranked(vectors @ vector)
        for name, order in (("keyword", by_word), ("meaning", by_meaning), ("both", both(by_word, by_meaning))):
            places[name].append(rank_needed(q, order, pieces))
            picked[name] = picked.get(name, 0) + in_picked(q, order, pieces)
    rewritten = DATA / "questions_open_rewritten.json"
    for name, phrases in (json.loads(rewritten.read_text(encoding="utf-8")) if rewritten.exists() else {}).items():
        places[name] = []
        for q in questions:
            texts = [q["question"], *phrases[str(q["id"])]]
            orders = [ranked(vectors @ v) for v in model.embed(texts)]
            places[name].append(rank_needed(q, both(*orders), pieces))
            picked[name] = picked.get(name, 0) + in_picked(q, both(*orders), pieces)
    print(f"{len(questions)} open questions the Act answers. All needed articles in the first N pieces:")
    for name, ranks in places.items():
        print(f"{name:21}", "  ".join(f"top {n}: {sum(r <= n for r in ranks)}" for n in CUTS), f"  20 pieces, at most 2 per article: {picked[name]}")
    print("\nid", *places, "needed", sep="\t")
    for i, q in enumerate(questions):
        print(q["id"], *(places[n][i] for n in places), ", ".join(q["must_find"]), sep="\t")
