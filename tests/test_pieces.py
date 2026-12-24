import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from app.search import lines  # noqa: E402
from build_index import cut  # noqa: E402

RECORDS = json.loads((ROOT / "data" / "act.json").read_text(encoding="utf-8"))["records"]


def test_no_line_of_the_law_is_lost():
    for r in RECORDS:
        kept = {line for p in cut(r) for line in p["text"].split("\n")}
        assert kept == set(r["text"].split("\n")), r["label"]


def test_points_keep_their_introduction():
    article_5 = next(r for r in RECORDS if r["label"] == "Article 5")
    emotions = next(p for p in cut(article_5) if "infer emotions" in p["text"])
    assert "shall be prohibited" in emotions["text"]


def test_saved_files_match_the_law_text():
    saved = json.loads((ROOT / "data" / "pieces.json").read_text(encoding="utf-8"))
    assert saved == [p for r in RECORDS for p in cut(r)]
    assert np.load(ROOT / "data" / "embeddings.npy").shape == (len(saved), 384)
    assert np.load(ROOT / "data" / "line_embeddings.npy").shape == (len(lines(saved)), 384)
    # Longest today: 219 words, 318 model tokens. The model reads at most 512 tokens.
    assert max(len(p["text"].split()) for p in saved) <= 250
