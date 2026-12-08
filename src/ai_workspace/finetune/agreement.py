"""Counts how often two models gave a post the same topic."""


def agreement(labels: dict[str, str], other: dict[str, str]) -> tuple[int, int]:
    """Return how many posts both models labelled alike, and how many both labelled.

    Each dict maps a web address to a topic. Posts only one model labelled do not count.
    """
    shared = labels.keys() & other.keys()
    return sum(labels[url] == other[url] for url in shared), len(shared)
