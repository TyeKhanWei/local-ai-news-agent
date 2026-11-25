from contextlib import closing

import pytest

from ai_workspace.core.storage.database import open_database


@pytest.fixture
def database(tmp_path):
    """An empty database in a temporary folder, closed when the test ends."""
    with closing(open_database(tmp_path / "data" / "news.db")) as connection:
        yield connection
