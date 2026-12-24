from app import llm


class Reply:
    def raise_for_status(self):
        pass

    def json(self):
        return {"choices": [{"message": {"content": '{"phrases": ["a", "b", "c", "d"]}'}}]}


def test_rewrite_sends_the_question_and_keeps_three_phrases(monkeypatch):
    sent = {}
    monkeypatch.setenv("GROQ_API_KEY", "test")
    monkeypatch.setattr(llm.requests, "post", lambda url, **kwargs: sent.update(kwargs) or Reply())
    assert llm.rewrite("Is my shop covered?", ["Article 2: Scope"]) == ["a", "b", "c"]
    assert sent["json"]["messages"][1]["content"] == "Is my shop covered?"
    assert "Article 2: Scope" in sent["json"]["messages"][0]["content"]
