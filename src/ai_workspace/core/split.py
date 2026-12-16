"""Puts each post in the training, validation or test part, the same way every time."""

import hashlib

from ai_workspace.core import config


def part_of(url: str) -> str:
    """Return "test", "valid" or "train" for a post.

    The choice comes from a hash of the web address, not from chance, so a post stays in
    the same part in every run and on every machine, and the split needs no saving.
    """
    number = int.from_bytes(hashlib.sha256(url.encode()).digest()[:8]) / 2**64
    if number < config.TEST_SHARE:
        return "test"
    if number < config.TEST_SHARE + config.VALID_SHARE:
        return "valid"
    return "train"


def is_test_post(url: str) -> bool:
    """Say whether a post belongs to the test set, which the model must never train on."""
    return part_of(url) == "test"
