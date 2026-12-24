"""Three ways to search the pieces of the Act. Each returns piece numbers, best first."""
import re

import numpy as np

K1, B = 1.5, 0.75  # usual BM25 settings
RRF = 60  # usual setting for joining two ranked lists


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


class Keywords:
    """BM25: a piece scores high if it holds the question's words, and rare words count more."""

    def __init__(self, texts):
        docs = [words(t) for t in texts]
        lengths = np.array([len(d) for d in docs])
        self.norm = K1 * (1 - B + B * lengths / lengths.mean())
        self.counts = {}
        for i, doc in enumerate(docs):
            for w in doc:
                row = self.counts.setdefault(w, {})
                row[i] = row.get(i, 0) + 1

    def scores(self, question):
        total = np.zeros(len(self.norm))
        for w in set(words(question)):
            row = self.counts.get(w)
            if row:
                where = np.fromiter(row, int)
                n = np.fromiter(row.values(), float)
                rarity = np.log(1 + (len(self.norm) - len(row) + 0.5) / (len(row) + 0.5))
                total[where] += rarity * n * (K1 + 1) / (n + self.norm[where])
        return total


def ranked(scores):
    return np.argsort(-scores, kind="stable")


def both(*rankings):
    """Reciprocal rank fusion: a piece that is near the top of both lists wins."""
    total = np.zeros(len(rankings[0]))
    for ranking in rankings:
        total[ranking] += 1 / (RRF + 1 + np.arange(len(ranking)))
    return ranked(total)


def pick(order, labels, count=20, per_article=2):
    """The first pieces in the list, with at most two from one article, so long articles don't fill it."""
    chosen, seen = [], {}
    for i in order:
        if len(chosen) == count:
            break
        if seen.get(labels[i], 0) < per_article:
            seen[labels[i]] = seen.get(labels[i], 0) + 1
            chosen.append(int(i))
    return chosen


def lines(pieces):
    """Every line of the pieces that have several, with its piece number. A list like Article 5 mixes many topics."""
    return [
        (i, line)
        for i, p in enumerate(pieces)
        if "\n" in p["text"]
        for line in p["text"].split("\n")
        if len(line.split()) >= 4
    ]


def by_meaning(question, vectors, line_vectors, owners):
    """Join two rankings: the whole piece against the question, and the piece's best single line."""
    whole = vectors @ question
    best = whole.copy()
    np.maximum.at(best, owners, line_vectors @ question)
    return both(ranked(whole), ranked(best))


SHARES = (6, 4, 3, 2)  # pieces from the most likely article, the second, and so on


def gather(order, labels, chosen=(), count=20):
    """Pieces from the chosen articles, most from the likeliest, then the best pieces from the other articles."""
    first = [i for label, share in zip(chosen, SHARES) for i in [i for i in order if labels[i] == label][:share]]
    first = [int(i) for i in first[:count]]
    return first + pick([i for i in order if labels[i] not in chosen], labels, count - len(first))
