# EU AI Act assistant

A student project that answers questions about the EU AI Act and shows the exact article for each answer. If the Act doesn't answer a question, it says "I can't find this in the Act."

**Student project. Not legal advice.**

**Try it: [eu-ai-act-assistant.onrender.com](https://eu-ai-act-assistant.onrender.com)** (the free server sleeps, so the first visit can take about a minute)

![The live app answering a question about chatbots, with the text of Article 50 next to the answer](docs/answer.png)

When the Act doesn't cover the question, the app says so:

![The live app saying it can't find an answer about copyright in the Act](docs/not-found.png)

Both pictures are real answers from the live app on 24 December 2026.

## How it works

```mermaid
flowchart TD
    Q[Question in everyday words] --> C[Small AI model picks up to 4 likely articles]
    C --> S[Search picks 20 of the 753 pieces of the law]
    S --> A[Larger AI model answers from those 20 pieces only]
    A --> K{Does it name a real piece of the law?}
    K -- Yes --> R[Answer with its articles]
    K -- No --> N["I can't find this in the Act."]
```

The code, not the AI, turns the used pieces into article numbers. So the app can't show an article that doesn't exist, but the AI can still misread the law.

- **Search:** compares meaning with [bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5), for each piece and for each single line in it.
- **AI models:** `openai/gpt-oss-20b` picks the articles and `openai/gpt-oss-120b` writes the answer, both on Groq's free plan.
- **App:** FastAPI and one HTML page, in Docker on Render's free plan. It uses about 300 MB of memory.

## Results so far

There are 50 test questions in everyday words. They were written with an AI assistant, and I checked each one against the law. 15 of them are sealed in a hidden file and will be used once, at the end. The numbers below are from the other 35.

![Bar chart. Right paragraphs found out of 28: keyword 9, meaning 21, both 21, meaning with single lines 22, with chosen articles 25](docs/search-comparison.svg)

Answers to the same 35 questions, before and after I improved the search and the instructions for the AI:

| | First run, 24 Dec 2026 | Second run, 25 Dec 2026 |
|---|---|---|
| Right answer | 20 of 28 | 26 of 28 |
| Partly right | 4 of 28 | 2 of 28 |
| Wrong answer | 1 of 28 | 0 of 28 |
| Said "can't find", but the Act has the answer | 3 of 28 | 0 of 28 |
| Named every needed article | 21 of 28 | 26 of 28 |
| Correctly said "can't find" | 7 of 7 | 7 of 7 |

The second run may look too good: I made the improvements after seeing the mistakes in these same questions. Two answers that were right in the first run were only partly right in the second.

An AI assistant marked both runs against the answers I had approved. I will mark the 15 hidden ones myself. Details are in [`results/`](results).

## Known problems

- **It can be wrong.** Asked if a boss may use software that reads stress in faces at work, it once missed the ban in Article 5 and said yes. That question is fixed: the likeliest article now gets more space, and the AI is told not to say "allowed" just because it sees no ban. Other questions can still go wrong.
- Questions that need two articles, or a list in an annex, are the hardest.
- It knows only the articles and annexes of the Act. It doesn't know the recitals, guidelines, court cases or national laws.
- The search was tuned on the 35 open questions, so those numbers may be too good. The hidden test is the fair one.

## Limits on use

- Each visitor can ask 10 questions a day. This count is in memory, so it starts again if the server restarts.
- The app's Groq project has its own limit of 30 requests a day for each model. Groq keeps that count, not the app. I tested it: after a restart, the app still refused new questions ([details](results/restart_test.txt)).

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

## Licences

The embedding model has the MIT licence. It runs with ONNX through [fastembed](https://github.com/qdrant/fastembed).
