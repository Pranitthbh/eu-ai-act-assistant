import hashlib
import json
import re
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parent.parent / "data"
ACT = json.loads((DATA / "act.json").read_text(encoding="utf-8"))
RECORDS = {r["label"]: r for r in ACT["records"]}
QUESTIONS = sorted(DATA.glob("questions_part*.json"))


def test_every_article_and_annex_is_there():
    articles = [label for label in RECORDS if label.startswith("Article")]
    expected = [str(n) for n in range(1, 114)] + ["4a", "60a", "75a", "75b", "75c", "75d"]
    assert sorted(articles) == sorted(f"Article {n}" for n in expected)
    assert len(RECORDS) - len(articles) == 14


def test_text_is_clean_and_not_empty():
    for r in RECORDS.values():
        assert len(r["text"]) > 100, r["label"]
        assert not re.search(r"[▼►◄\x00]", r["text"]), r["label"]


def test_july_2026_changes_are_in_the_text():
    assert "2 December 2027" in RECORDS["Article 113"]["text"]
    assert RECORDS["Article 4a"]["changed_2026"]
    assert not RECORDS["Article 86"]["changed_2026"]


# The questions stay out of the public repo until the hidden test is finished.
@pytest.mark.skipif(not QUESTIONS, reason="test questions are not published yet")
def test_questions_point_to_real_articles():
    questions = [q for f in QUESTIONS for q in json.loads(f.read_text(encoding="utf-8"))]
    assert [q["id"] for q in questions] == list(range(1, 51))
    for q in questions:
        assert set(q["must_find"] + q["also_ok"]) <= RECORDS.keys(), q["id"]
        assert bool(q["must_find"]) != ("not in the act" in q["tags"]), q["id"]


# The hidden file is only fingerprinted here. Its questions are not read until the final test.
@pytest.mark.skipif(not (DATA / "questions_hidden.json").exists(), reason="test questions are not published yet")
def test_hidden_questions_have_not_changed():
    fingerprint = hashlib.sha256((DATA / "questions_hidden.json").read_bytes()).hexdigest()
    assert fingerprint == (DATA / "hidden_fingerprint.txt").read_text(encoding="utf-8").strip()
    assert len(json.loads((DATA / "questions_open.json").read_text(encoding="utf-8"))) == 35
