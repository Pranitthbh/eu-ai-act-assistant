from app import llm


class Reply:
    def raise_for_status(self):
        pass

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
