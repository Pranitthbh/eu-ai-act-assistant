"""Pick 15 hidden test questions at random (12 the Act answers, 3 it does not).

Run once, before any search is compared. It prints counts only, never the hidden questions.
"""
import hashlib
import json
import random
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
HIDDEN = DATA / "questions_hidden.json"
NEEDED = ("two", "annex", "july 2026")

if __name__ == "__main__":
    if HIDDEN.exists():
        raise SystemExit("The hidden questions are already sealed. Nothing changed.")
    questions = [q for n in (1, 2) for q in json.loads((DATA / f"questions_part{n}.json").read_text(encoding="utf-8"))]
    answered = [q for q in questions if q["must_find"]]
    not_in_act = [q for q in questions if not q["must_find"]]
    rng = random.Random(20261224)
    # Draw again until the hidden set has at least two questions of each special kind.
    while True:
        hidden = rng.sample(answered, 12) + rng.sample(not_in_act, 3)
        if all(sum(tag in q["tags"] for q in hidden) >= 2 for tag in NEEDED):
            break
    hidden_ids = {q["id"] for q in hidden}
    open_questions = [q for q in questions if q["id"] not in hidden_ids]
    sealed = json.dumps(sorted(hidden, key=lambda q: q["id"]), ensure_ascii=False, indent=1)
    HIDDEN.write_text(sealed, encoding="utf-8")
    (DATA / "questions_open.json").write_text(json.dumps(open_questions, ensure_ascii=False, indent=1), encoding="utf-8")
    (DATA / "hidden_fingerprint.txt").write_text(hashlib.sha256(sealed.encode()).hexdigest() + "\n", encoding="utf-8")
    print(f"{len(hidden)} hidden, {len(open_questions)} open")
