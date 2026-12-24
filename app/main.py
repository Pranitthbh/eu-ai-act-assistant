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

DATA = Path(__file__).resolve().parent.parent / "data"
PIECES = json.loads((DATA / "pieces.json").read_text(encoding="utf-8"))
VECTORS = np.load(DATA / "embeddings.npy")
MODEL = TextEmbedding("BAAI/bge-small-en-v1.5", cache_dir=os.getenv("MODEL_DIR"), threads=1)

app = FastAPI(title="EU AI Act search test")


def peak_memory_mb():
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(peak / (1024 * 1024 if sys.platform == "darwin" else 1024))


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
    # The vectors have length 1, so the dot product is the cosine similarity.
    scores = VECTORS @ next(iter(MODEL.embed([q])))
    best = np.argsort(-scores)[:3]
    return {
        "question": q,
        "results": [{**PIECES[i], "score": round(float(scores[i]), 3)} for i in best],
        "peak_memory_mb": peak_memory_mb(),
    }
