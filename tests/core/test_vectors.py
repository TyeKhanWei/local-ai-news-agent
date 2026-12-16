import pytest

from ai_workspace.core import vectors


def test_cosine_similarity_is_1_for_the_same_direction_and_0_for_unrelated():
    assert vectors.cosine([1.0, 2.0], [2.0, 4.0]) == pytest.approx(1.0)
    assert vectors.cosine([1.0, 0.0], [0.0, 3.0]) == pytest.approx(0.0)
    assert vectors.cosine([1.0, 1.0], [1.0, 0.0]) == pytest.approx(0.7071, abs=1e-4)


def test_a_zero_vector_is_similar_to_nothing():
    assert vectors.cosine([0.0, 0.0], [1.0, 0.0]) == 0.0


def test_the_mean_averages_each_number():
    assert vectors.mean([[1.0, 2.0], [3.0, 6.0]]) == [2.0, 4.0]


def test_the_mean_of_nothing_stops_with_an_error():
    with pytest.raises(ValueError, match="no vectors"):
        vectors.mean([])
