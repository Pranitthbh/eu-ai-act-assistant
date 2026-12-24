"""Let the small model choose likely articles from the list of titles, for each open question.

Uses 35 of the 100 free Groq calls a day. Saves after every call, so it can be started again.
"""
import json
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.llm import choose  # noqa: E402

DATA = ROOT / "data"
OUT = DATA / "questions_open_chosen.json"

if __name__ == "__main__":
    records = json.loads((DATA / "act.json").read_text(encoding="utf-8"))["records"]
    titles = {r["label"]: r["title"] for r in records}
    done = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    for q in json.loads((DATA / "questions_open.json").read_text(encoding="utf-8")):
        key = str(q["id"])
        if key in done:
            continue
        for wait in (30, 60, None):
            try:
                done[key] = choose(q["question"], titles)
                break
            except requests.HTTPError as error:
                # 429 means too many calls or tokens this minute.
                if error.response.status_code != 429 or wait is None:
                    raise SystemExit(f"Groq said {error.response.status_code}: {error.response.text[:300]}")
                time.sleep(wait)
        OUT.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
        print(key, ", ".join(done[key]), sep=" | ", flush=True)
        time.sleep(20)  # at most 8,000 tokens a minute
