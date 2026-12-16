"""Maths on embedding vectors, the lists of numbers that capture a text's meaning."""

import math


def cosine(a: list[float], b: list[float]) -> float:
    """How closely two vectors point the same way: 1 the same, 0 unrelated, -1 opposite."""
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    lengths = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / lengths if lengths else 0.0


def mean(vectors: list[list[float]]) -> list[float]:
    """Return the average of several vectors of the same length, number by number."""
    if not vectors:
        raise ValueError("the average of no vectors is undefined")
    return [sum(numbers) / len(vectors) for numbers in zip(*vectors, strict=True)]
