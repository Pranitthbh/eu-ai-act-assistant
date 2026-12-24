"""Cut the Act into small pieces and turn each piece into numbers (an embedding).

Run on your own computer, not on the server: python scripts/build_index.py
Reads data/act.json, writes data/pieces.json and data/embeddings.npy.
"""
import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
MODEL = "BAAI/bge-small-en-v1.5"
# shortcut: words, not model tokens. The model reads 512 tokens; the test checks a safe limit.
MAX_WORDS = 220


def cut(record):
    """Pieces of one article. A new numbered paragraph starts a new piece."""
    pieces, current, intro = [], [], ""
    for line in record["text"].split("\n"):
        starts_paragraph = re.match(r"\d+[a-z]?\. ", line)
        too_long = len(" ".join(current + [line]).split()) > MAX_WORDS
        if current and (starts_paragraph or too_long):
            pieces.append(current)
            # Points like "(f)" mean little without the sentence that introduces them.
            current = [intro] if intro and not starts_paragraph else []
        if starts_paragraph:
            intro = line if line.endswith(":") else ""
        current.append(line)
    pieces.append(current)
    return [
        {"label": record["label"], "title": record["title"], "text": "\n".join(p)}
        for p in pieces
    ]


def embedding_text(piece):
    return f"{piece['label']} {piece['title']}\n{piece['text']}"


if __name__ == "__main__":
    import numpy as np
    from fastembed import TextEmbedding

    records = json.loads((DATA / "act.json").read_text(encoding="utf-8"))["records"]
    pieces = [p for r in records for p in cut(r)]
    vectors = np.array(list(TextEmbedding(MODEL).embed([embedding_text(p) for p in pieces])), dtype="float32")
    (DATA / "pieces.json").write_text(json.dumps(pieces, ensure_ascii=False, indent=1), encoding="utf-8")
    np.save(DATA / "embeddings.npy", vectors)
    print(f"{len(pieces)} pieces saved, {vectors.shape[1]} numbers each")
