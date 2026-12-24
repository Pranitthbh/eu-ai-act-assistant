"""Calls to the AI model on Groq. The key comes from the GROQ_API_KEY environment variable."""
import json
import os

import requests

URL = "https://api.groq.com/openai/v1/chat/completions"
REWRITE_MODEL = "openai/gpt-oss-20b"

REWRITE = """You help search the text of the EU AI Act. People ask in everyday words, but the Act uses legal words.
Rewrite the question as 1 to 3 short search phrases in the Act's own legal wording.
Use the Act's names for people and things, such as provider, deployer, importer, distributor, high-risk AI system, general-purpose AI model.
If the question has parts that different articles would answer, write one phrase for each part.
Do not answer the question."""

PHRASES = {
    "type": "object",
    "properties": {"phrases": {"type": "array", "items": {"type": "string"}}},
    "required": ["phrases"],
    "additionalProperties": False,
}


def ask(model, system, user, schema):
    """One answer from the model, as JSON that follows the schema."""
    response = requests.post(
        URL,
        headers={"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}"},
        json={
            "model": model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": 0,
            "reasoning_effort": "low",
            "max_completion_tokens": 1000,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "reply", "strict": True, "schema": schema},
            },
        },
        timeout=30,
    )
    response.raise_for_status()
    return json.loads(response.json()["choices"][0]["message"]["content"])


def rewrite(question, titles=()):
    """Search phrases in legal words. The article titles, if given, show the model the Act's wording."""
    system = REWRITE
    if titles:
        system += "\nTitles of the articles and annexes, to show you the wording:\n" + "\n".join(titles)
    return ask(REWRITE_MODEL, system, question, PHRASES)["phrases"][:3]
