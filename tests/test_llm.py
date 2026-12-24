import pytest

from app import llm


class Reply:
    def __init__(self, status_code=200, **headers):
        self.status_code = status_code
        self.headers = {name.replace("_", "-"): value for name, value in headers.items()}

    def raise_for_status(self):
        if self.status_code != 200:
            raise llm.requests.HTTPError(response=self)

    def json(self):
        return {"choices": [{"message": {"content": '{"labels": ["Article 2", "Article 999", "Article 2", "Annex I"]}'}}]}


def test_choose_keeps_only_real_articles(monkeypatch):
    sent = {}
    monkeypatch.setenv("GROQ_API_KEY", "test")
    monkeypatch.setattr(llm.requests, "post", lambda url, **kwargs: sent.update(kwargs) or Reply())
    assert llm.choose("Is my shop covered?", {"Article 2": "Scope", "Annex I": "Laws"}) == ["Article 2", "Annex I"]
    assert sent["json"]["messages"][1]["content"] == "Is my shop covered?"
    assert "Article 2: Scope" in sent["json"]["messages"][0]["content"]


def test_missing_key_still_asks_groq(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr(llm.requests, "post", lambda url, **kwargs: Reply())
    assert llm.choose("Is my shop covered?", {"Article 2": "Scope"}) == ["Article 2"]


def test_waits_once_when_the_minute_limit_is_reached(monkeypatch):
    waits, replies = [], [Reply(429, retry_after="12.5"), Reply()]
    monkeypatch.setattr(llm.time, "sleep", waits.append)
    monkeypatch.setattr(llm.requests, "post", lambda url, **kwargs: replies.pop(0))
    assert llm.choose("?", {"Article 2": "Scope"}) == ["Article 2"]
    assert waits == [12.5]


@pytest.mark.parametrize("reply", [Reply(429, retry_after="3600"), Reply(429)])
def test_does_not_wait_for_the_daily_limit(monkeypatch, reply):
    monkeypatch.setattr(llm.time, "sleep", lambda seconds: pytest.fail("waited"))
    monkeypatch.setattr(llm.requests, "post", lambda url, **kwargs: reply)
    with pytest.raises(llm.requests.HTTPError):
        llm.choose("?", {"Article 2": "Scope"})
