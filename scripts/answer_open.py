"""Answer the open questions with the app's own search and answer step.

One full run uses most of a day's free Groq tokens. Saves after every call, so it can be started again.
Give question ids to answer only those again: python scripts/answer_open.py 35 45
The final test, run once at the end: python scripts/answer_open.py hidden
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.answer import answer  # noqa: E402
from app.llm import choose  # noqa: E402
from app.main import TITLES, find  # noqa: E402

if __name__ == "__main__":
    name = "hidden" if sys.argv[1:] == ["hidden"] else "open"
    OUT = ROOT / "data" / f"questions_{name}_answers.json"
    raw = (ROOT / "data" / f"questions_{name}.json").read_bytes()
    if name == "hidden" and hashlib.sha256(raw).hexdigest() != (ROOT / "data" / "hidden_fingerprint.txt").read_text().strip():
        raise SystemExit("The hidden file has changed since it was sealed.")
    questions = json.loads(raw)
    done = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    again = set() if name == "hidden" else set(sys.argv[1:])
    for q in questions:
        key = str(q["id"])
        if key not in again if again else key in done:
            continue
        for wait in (60, 120, None):
            try:
                chosen = choose(q["question"], TITLES)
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
