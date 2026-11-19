"""Download from the web safely: HTTPS only, with a timeout and a size limit."""

import http.client
import urllib.request

from ai_workspace.core import config

# Everything that can go wrong while downloading: the network or the server.
WEB_ERRORS = (OSError, http.client.HTTPException)

# This opener speaks HTTPS and nothing else, so no address can make it read a local file.
_https_only = urllib.request.OpenerDirector()
for _handler in (
    urllib.request.HTTPSHandler,
    urllib.request.HTTPRedirectHandler,
    urllib.request.HTTPDefaultErrorHandler,
    urllib.request.HTTPErrorProcessor,
    urllib.request.UnknownHandler,
):
    _https_only.add_handler(_handler())
_https_only.addheaders = [("User-Agent", config.WEB_USER_AGENT)]


def download(url: str) -> bytes:
    """Fetch one address and return its raw contents, up to the size limit."""
    with _https_only.open(url, timeout=config.WEB_TIMEOUT_SECONDS) as response:
        return response.read(config.WEB_MAX_BYTES)
