import numpy as np

from app.search import Keywords, both, by_meaning, gather, lines, pick, ranked


def test_keywords_prefer_the_rare_word():
    search = Keywords(["the lift and the shop", "the shop and the shop", "the law and the rule"])
    assert ranked(search.scores("the lift"))[0] == 0
    assert search.scores("banana").sum() == 0


def test_both_rewards_agreement():
    # Piece 1 is second in both lists. Pieces 0 and 2 are first in one and last in the other.
    assert both(np.array([0, 1, 3, 2]), np.array([2, 1, 3, 0]))[0] == 1


def test_pick_takes_at_most_two_pieces_from_one_article():
    assert pick([0, 1, 2, 3, 4], ["A", "A", "A", "B", "C"], count=3) == [0, 1, 3]


def test_gather_puts_chosen_articles_first():
    labels = ["A", "B", "C", "C", "C"]
    assert gather([0, 1, 2, 3, 4], labels, ["C"], count=4) == [2, 3, 4, 0]
    assert gather([0, 1, 2, 3, 4], labels, ["C"], count=2) == [2, 3]


def test_the_likeliest_article_gets_the_most_pieces():
    labels = ["A"] * 10 + ["B"] * 10
    assert gather(range(20), labels, ["B", "A"], count=10) == [10, 11, 12, 13, 14, 15, 0, 1, 2, 3]


def test_one_matching_line_lifts_its_piece():
    pieces = [{"text": "one short line"}, {"text": "a first long line\na second long line"}, {"text": "last"}]
    assert lines(pieces) == [(1, "a first long line"), (1, "a second long line")]
    whole = np.array([[0.5, 0], [0.1, 0], [0.4, 0]])
    order = by_meaning(np.array([1.0, 0]), whole, np.array([[0.0, 0], [0.9, 0]]), [1, 1])
    assert list(order[:2]) == [0, 1]
