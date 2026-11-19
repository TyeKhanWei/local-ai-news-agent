import io

import pytest

from ai_workspace.core import config, web


@pytest.mark.parametrize("address", ["file:///etc/hosts", "http://example.com/feed"])
def test_download_refuses_anything_but_https(address):
    with pytest.raises(OSError, match="unknown url type"):
        web.download(address)


def test_download_uses_the_timeout_and_the_size_limit(monkeypatch):
    opened = []

    def fake_open(url, timeout):
        opened.append((url, timeout))
        return io.BytesIO(b"x" * 50)

    monkeypatch.setattr(config, "WEB_MAX_BYTES", 10)
    monkeypatch.setattr(web._https_only, "open", fake_open)

    assert web.download("https://example.com/feed") == b"x" * 10
    assert opened == [("https://example.com/feed", config.WEB_TIMEOUT_SECONDS)]
