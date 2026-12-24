"""Answer the open questions with the app's own search and answer step.

One full run uses most of a day's free Groq tokens. Saves after every call, so it can be started again.
Give question ids to answer only those again: python scripts/answer_open.py 35 45
"""
import json
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.answer import answer  # noqa: E402
from app.llm import choose  # noqa: E402
from app.main import PIECES, find  # noqa: E402

OUT = ROOT / "data" / "questions_open_answers.json"

if __name__ == "__main__":
    questions = json.loads((ROOT / "data" / "questions_open.json").read_text(encoding="utf-8"))
    done = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    titles = {p["label"]: p["title"] for p in PIECES}
    again = set(sys.argv[1:])
    for q in questions:
        key = str(q["id"])
        if key not in again if again else key in done:
            continue
        for wait in (60, 120, None):
            try:
                chosen = choose(q["question"], titles)
                reply = answer(q["question"], find(q["question"], chosen))
                break
            except requests.HTTPError as error:
                # 429 means too many calls or tokens this minute or today.
                if error.response.status_code != 429 or wait is None:
                    raise SystemExit(f"Groq said {error.response.status_code}: {error.response.text[:300]}")
                time.sleep(wait)
        reply["sources"] = [{"label": p["label"], "text": p["text"]} for p in reply["sources"]]
        reply["chosen"] = chosen
        done[key] = reply
        OUT.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
        print(key, "answered" if reply["found"] else "not found", flush=True)
        time.sleep(50)  # at most 8,000 tokens a minute
