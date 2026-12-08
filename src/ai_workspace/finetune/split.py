"""Puts each post in the training set or the test set, the same way every time."""

import hashlib

from ai_workspace.core import config


def is_test_post(url: str) -> bool:
    """Say whether a post belongs to the test set, which the model must never train on.

    The choice comes from a hash of the web address, not from chance, so a post stays on
    the same side in every run and on every machine, and the split needs no saving.
    """
    number = int.from_bytes(hashlib.sha256(url.encode()).digest()[:8])
    return number / 2**64 < config.TEST_SHARE
