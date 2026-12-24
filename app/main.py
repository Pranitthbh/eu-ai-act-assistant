"""Early memory test: load the embedding model and answer one search."""
import json
import os
import resource
import sys
from pathlib import Path
from typing import Annotated

import numpy as np
from fastapi import FastAPI, Query
from fastembed import TextEmbedding

from app.search import by_meaning, gather, lines

DATA = Path(__file__).resolve().parent.parent / "data"
PIECES = json.loads((DATA / "pieces.json").read_text(encoding="utf-8"))
LABELS = [p["label"] for p in PIECES]
VECTORS = np.load(DATA / "embeddings.npy")
LINE_VECTORS = np.load(DATA / "line_embeddings.npy")
OWNERS = [i for i, _ in lines(PIECES)]
MODEL = TextEmbedding("BAAI/bge-small-en-v1.5", cache_dir=os.getenv("MODEL_DIR"), threads=1)

app = FastAPI(title="EU AI Act search test")


def peak_memory_mb():
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(peak / (1024 * 1024 if sys.platform == "darwin" else 1024))


def find(question, chosen=()):
    """20 pieces of the Act for this question. Articles chosen from the list of titles come first."""
    order = by_meaning(next(iter(MODEL.embed([question]))), VECTORS, LINE_VECTORS, OWNERS)
    return [PIECES[i] for i in gather(order, LABELS, chosen)]


@app.get("/")
def health():
    return {
        "status": "ok",
        "law_text_date": "2026-07-27",
        "note": "Student project. Not legal advice.",
        "peak_memory_mb": peak_memory_mb(),
    }


@app.get("/search")
def search(q: Annotated[str, Query(min_length=3, max_length=300)]):
    return {
        "question": q,
        "results": find(q)[:3],
        "peak_memory_mb": peak_memory_mb(),
    }
