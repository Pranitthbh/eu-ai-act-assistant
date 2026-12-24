# EU AI Act assistant

A student project that answers questions about the EU AI Act and shows the exact article for each answer. If the Act doesn't answer a question, it says "I can't find this in the Act."

**Student project. Not legal advice.**

Work in progress. The final test results will be added here.

## How it works

1. A small AI model reads the list of article titles and picks up to 4 likely articles.
2. A search compares the meaning of the question with 753 pieces of the law and gives 20 pieces to a larger AI model.
3. The larger model may use only those pieces. It writes a short answer and says which pieces it used.
4. The code turns those pieces into article numbers. An answer without a real piece of the law is not shown.

Both models run on Groq's free plan: `openai/gpt-oss-20b` and `openai/gpt-oss-120b`.

## Limits on use

- Each visitor can ask 10 questions a day. This count is in memory, so it starts again if the server restarts.
- The app's Groq project should have its own daily limit. Groq keeps that count, so a restart can't reset it.

## Run it

Copy `.env.example` to `.env` and put your Groq key in it. Never upload `.env`.

```
docker build -t eu-ai-act-assistant .
docker run -p 8000:8000 --env-file .env eu-ai-act-assistant
```

Then open `http://localhost:8000`.

Run the tests (Python 3.12 or newer):

```
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest
```

## The law text

- Source: [EUR-Lex, Regulation (EU) 2024/1689, consolidated version of 27 July 2026](https://eur-lex.europa.eu/eli/reg/2024/1689/2026-07-27/eng). © European Union, reused under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Changes made here: `scripts/split_act.py` cuts the text into articles and annexes and leaves out chapter headings, change markers, footnotes and the closing formula. `scripts/build_index.py` cuts it into smaller pieces.
- The consolidated text is for information only and has no legal effect. It does not include the recitals.

## The embedding model

[bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5) (MIT licence), run with ONNX through [fastembed](https://github.com/qdrant/fastembed).
