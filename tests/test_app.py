import json
from pathlib import Path

import fastembed
import numpy as np
import pytest
import requests
from fastapi.testclient import TestClient


class FakeModel:
    """Stands in for the embedding model, so the tests need no download."""

    def __init__(self, *args, **kwargs):
        pass

    def embed(self, texts):
        return iter([np.ones(384, dtype="float32") for _ in texts])


with pytest.MonkeyPatch.context() as patch:
    patch.setattr(fastembed, "TextEmbedding", FakeModel)
    from app import limits, main

client = TestClient(main.app)
GOOD = {"found": True, "answer": "Yes.", "sources": []}


@pytest.fixture(autouse=True)
def no_groq(monkeypatch):
    monkeypatch.setattr(main, "visitors", limits.Visitors())
    monkeypatch.setattr(main, "choose", lambda question, titles: ["Article 50"])
    monkeypatch.setattr(main, "answer", lambda question, pieces: GOOD)


def groq_error(status):
    def fail(*args):
        response = requests.Response()
        response.status_code = status
        raise requests.HTTPError(response=response)

    return fail


def ask(question="Is it a bot?", **headers):
    return client.post("/ask", json={"question": question}, headers=headers)


def test_page_shows_the_note_and_the_date_of_the_law():
    html = client.get("/").text
    act = json.loads((Path(main.DATA) / "act.json").read_text(encoding="utf-8"))
    assert "Student project. Not legal advice." in html
    assert f'datetime="{act["version_date"]}"' in html and act["source_url"] in html


def test_chosen_articles_reach_the_answer_step(monkeypatch):
    seen = []
    monkeypatch.setattr(main, "answer", lambda question, pieces: seen.append((question, pieces)) or GOOD)
    assert ask("  Is it a bot?  ").json() == GOOD
    question, pieces = seen[0]
    assert question == "Is it a bot?" and len(pieces) == 20 and pieces[0]["label"] == "Article 50"


@pytest.mark.parametrize("question", ["", "    ", "a" * 301])
def test_bad_questions_are_refused_before_groq(question):
    assert ask(question).status_code == 422
    assert main.visitors.counts == {}


def test_still_answers_when_choosing_articles_fails(monkeypatch):
    monkeypatch.setattr(main, "choose", groq_error(429))
    assert ask().json() == GOOD


@pytest.mark.parametrize("groq, ours, words", [(429, 429, "free AI limit"), (500, 503, "problem")])
def test_groq_errors_become_clear_messages(monkeypatch, groq, ours, words):
    monkeypatch.setattr(main, "answer", groq_error(groq))
    reply = ask()
    assert reply.status_code == ours and words in reply.json()["detail"]


def test_each_visitor_has_a_daily_limit(monkeypatch):
    for _ in range(limits.PER_DAY):
        assert ask(**{"cf-connecting-ip": "1.1.1.1"}).status_code == 200
    assert ask(**{"cf-connecting-ip": "1.1.1.1"}).status_code == 429
    assert ask(**{"cf-connecting-ip": "2.2.2.2"}).status_code == 200
    main.visitors.day = None  # a new day
    assert ask(**{"cf-connecting-ip": "1.1.1.1"}).status_code == 200
