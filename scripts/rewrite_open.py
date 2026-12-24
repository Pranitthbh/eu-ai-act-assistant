"""Rewrite the open questions in legal words, with and without the article titles as a guide.

Uses about 56 of the 100 free Groq calls a day. Saves after every call, so it can be started again.
"""
import json
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.llm import rewrite  # noqa: E402

DATA = ROOT / "data"
OUT = DATA / "questions_open_rewritten.json"

if __name__ == "__main__":
    records = json.loads((DATA / "act.json").read_text(encoding="utf-8"))["records"]
    guides = {"rewritten": (), "rewritten with titles": [f"{r['label']}: {r['title']}" for r in records]}
    questions = [q for q in json.loads((DATA / "questions_open.json").read_text(encoding="utf-8")) if q["must_find"]]
    done = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    for name, titles in guides.items():
        for q in questions:
            saved = done.setdefault(name, {})
            if str(q["id"]) in saved:
                continue
            for wait in (30, 60, None):
                try:
                    saved[str(q["id"])] = rewrite(q["question"], titles)
                    break
                except requests.HTTPError as error:
                    # 429 means too many calls or tokens this minute.
                    if error.response.status_code != 429 or wait is None:
                        raise SystemExit(f"Groq said {error.response.status_code}: {error.response.text[:300]}")
                    time.sleep(wait)
            OUT.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
            time.sleep(6.5 if not titles else 16)  # at most 10 calls and 8,000 tokens a minute
        print(f"{name}: {len(done[name])} questions done", flush=True)
