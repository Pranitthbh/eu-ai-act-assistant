"""The web app: one page, and /ask, which finds the right pieces of the Act and answers from them."""
import json
import logging
import os
import resource
import sys
from pathlib import Path
from typing import Annotated

import numpy as np
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastembed import TextEmbedding
from pydantic import BaseModel, StringConstraints
from requests import HTTPError, RequestException

from app.answer import answer
from app.limits import PER_DAY, Visitors
from app.llm import choose
from app.search import by_meaning, gather, lines

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
PIECES = json.loads((DATA / "pieces.json").read_text(encoding="utf-8"))
LABELS = [p["label"] for p in PIECES]
TITLES = {p["label"]: p["title"] for p in PIECES}
VECTORS = np.load(DATA / "embeddings.npy")
LINE_VECTORS = np.load(DATA / "line_embeddings.npy")
OWNERS = [i for i, _ in lines(PIECES)]
MODEL = TextEmbedding("BAAI/bge-small-en-v1.5", cache_dir=os.getenv("MODEL_DIR"), threads=1)

log = logging.getLogger("uvicorn.error")
visitors = Visitors()
app = FastAPI(title="EU AI Act assistant")


class Question(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=300)]


def peak_memory_mb():
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(peak / (1024 * 1024 if sys.platform == "darwin" else 1024))


def find(question, chosen=()):
    """20 pieces of the Act for this question. Articles chosen from the list of titles come first."""
    order = by_meaning(next(iter(MODEL.embed([question]))), VECTORS, LINE_VECTORS, OWNERS)
    return [PIECES[i] for i in gather(order, LABELS, chosen)]


@app.get("/")
def page():
    return FileResponse(HERE / "index.html")


@app.get("/health")
def health():
    return {"status": "ok", "peak_memory_mb": peak_memory_mb()}


@app.post("/ask")
def ask(body: Question, request: Request):
    # Render sits behind Cloudflare, which sets this header itself, so a visitor can't fake it.
    visitor = request.headers.get("cf-connecting-ip") or request.client.host
    if not visitors.allow(visitor):
        raise HTTPException(429, f"You have asked {PER_DAY} questions today, which is the limit. Please come back tomorrow.")
    try:
        chosen = choose(body.question, TITLES)
    except (RequestException, ValueError) as error:
        # The search still works without this step, only a little less well.
        log.warning("choosing articles failed: %s", error)
        chosen = ()
    try:
        return answer(body.question, find(body.question, chosen))
    except HTTPError as error:
        log.warning("answering failed: %s", error)
        if error.response.status_code == 429:
            raise HTTPException(429, "The free AI limit is used up for now. Please try again in a few minutes, or tomorrow.")
        raise HTTPException(503, "The AI service has a problem. Please try again later.")
    except (RequestException, ValueError) as error:
        log.warning("answering failed: %s", error)
        raise HTTPException(503, "The AI service did not answer. Please try again.")
