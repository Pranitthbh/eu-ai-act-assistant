import numpy as np

from app.search import Keywords, both, ranked


def test_keywords_prefer_the_rare_word():
    search = Keywords(["the lift and the shop", "the shop and the shop", "the law and the rule"])
    assert ranked(search.scores("the lift"))[0] == 0
    assert search.scores("banana").sum() == 0


def test_both_rewards_agreement():
    # Piece 1 is second in both lists. Pieces 0 and 2 are first in one and last in the other.
    assert both(np.array([0, 1, 3, 2]), np.array([2, 1, 3, 0]))[0] == 1
