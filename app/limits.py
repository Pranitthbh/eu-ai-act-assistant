"""A small limit for each visitor, so one person can't use up the free daily answers.

shortcut: kept in memory, so it starts again when the server restarts. The real daily limit is the one
set on the Groq project, because Groq keeps that count.
"""
from datetime import datetime, timezone

PER_DAY = 10


class Visitors:
    def __init__(self):
        self.day, self.counts = None, {}

    def allow(self, visitor):
        today = datetime.now(timezone.utc).date()
        if today != self.day:
            self.day, self.counts = today, {}
        self.counts[visitor] = self.counts.get(visitor, 0) + 1
        return self.counts[visitor] <= PER_DAY
