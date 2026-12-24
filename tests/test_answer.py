import pytest

from app import answer as module

PIECES = [
    {"label": "Article 4", "title": "AI literacy", "text": "Text four."},
    {"label": "Article 50", "title": "Transparency", "text": "Text fifty."},
]


def reply_with(monkeypatch, found, answer, sources):
    sent = []
    reply = {"found": found, "answer": answer, "sources": sources}
    monkeypatch.setattr(module, "ask", lambda *args: sent.append(args) or reply)
    return sent


def test_answer_gives_the_pieces_it_used(monkeypatch):
    sent = reply_with(monkeypatch, True, "Yes.", [2, 2, 9])
    assert module.answer("Must I say it is a bot?", PIECES) == {"found": True, "answer": "Yes.", "sources": [PIECES[1]]}
    assert "[2] Article 50, Transparency\nText fifty." in sent[0][2]


@pytest.mark.parametrize("reply", [(False, "", []), (False, "Maybe.", [1]), (True, "Yes.", []), (True, "Yes.", [0, 3]), (True, " ", [1])])
def test_no_answer_without_a_real_source(monkeypatch, reply):
    reply_with(monkeypatch, *reply)
    assert module.answer("?", PIECES) == {"found": False, "answer": module.NOT_FOUND, "sources": []}
