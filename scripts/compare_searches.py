"""Compare the searches on the open questions the Act answers. The hidden file is never read here.

A search passes a question only if the exact paragraphs that answer it are in the 20 pieces given to the AI.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
from fastembed import TextEmbedding

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from app.search import Keywords, both, by_meaning, gather, lines, ranked  # noqa: E402
from build_index import MODEL, embedding_text  # noqa: E402

DATA = ROOT / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


if __name__ == "__main__":
    pieces, needed, chosen = load("pieces.json"), load("questions_open_passages.json"), load("questions_open_chosen.json")
    questions = [q for q in load("questions_open.json") if q["must_find"]]
    labels = [p["label"] for p in pieces]
    vectors, line_vectors = np.load(DATA / "embeddings.npy"), np.load(DATA / "line_embeddings.npy")
    owners = [i for i, _ in lines(pieces)]
    keywords = Keywords([embedding_text(p) for p in pieces])
    model = TextEmbedding(MODEL, cache_dir=os.getenv("MODEL_DIR"))
    missed = {}
    for q, vector in zip(questions, model.embed([q["question"] for q in questions])):
        key = str(q["id"])
        word, meaning = ranked(keywords.scores(q["question"])), ranked(vectors @ vector)
        with_lines = by_meaning(vector, vectors, line_vectors, owners)
        for name, picked in {
            "keyword": gather(word, labels),
            "meaning": gather(meaning, labels),
            "keyword + meaning": gather(both(word, meaning), labels),
            "meaning + single lines": gather(with_lines, labels),
            "meaning + single lines + chosen articles": gather(with_lines, labels, chosen[key]),
        }.items():
            # Each group lists paragraphs that say the same thing; one of them is enough.
            passed = all(set(group) & set(picked) for group in needed[key])
            missed.setdefault(name, []).extend([] if passed else [key])
    print(f"{len(questions)} open questions the Act answers. Exact paragraphs found in the 20 pieces:")
    for name, ids in missed.items():
        print(f"{name:42}{len(questions) - len(ids)} of {len(questions)}   missed: {', '.join(ids)}")
