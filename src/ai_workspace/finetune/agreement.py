"""Counts how often two models gave a post the same topic."""

from collections import Counter

from ai_workspace.finetune.split import is_test_post


def agreement(labels: dict[str, str], other: dict[str, str]) -> tuple[int, int]:
    """Return how many posts both models labelled alike, and how many both labelled.

    Each dict maps a web address to a topic. Posts only one model labelled do not count.
    """
    shared = labels.keys() & other.keys()
    return sum(labels[url] == other[url] for url in shared), len(shared)


def only_test_posts(labels: dict[str, str]) -> dict[str, str]:
    """Return the labels of the posts kept apart for testing."""
    return {url: topic for url, topic in labels.items() if is_test_post(url)}


def always_commonest(labels: dict[str, str]) -> tuple[str, int, int]:
    """Return the commonest topic, and how many posts a model that always says it gets right.

    This is the lazy baseline: a model must beat it to show it learned anything.
    """
    topic, count = Counter(labels.values()).most_common(1)[0]
    return topic, count, len(labels)


def agreement_by_topic(
    teacher: dict[str, str], other: dict[str, str]
) -> dict[str, tuple[int, int]]:
    """Return, for each of the teacher's topics, how many posts the other model got alike of how many."""
    counts: dict[str, tuple[int, int]] = {}
    for url in sorted(teacher.keys() & other.keys()):
        right, total = counts.get(teacher[url], (0, 0))
        counts[teacher[url]] = (right + (teacher[url] == other[url]), total + 1)
    return counts
