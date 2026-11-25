from contextlib import closing

from ai_workspace.core.storage.articles import (
    save_new_articles,
)
from ai_workspace.core.storage.database import open_database


def test_saved_articles_are_still_there_after_reopening(tmp_path, article):
    path = tmp_path / "news.db"
    with closing(open_database(path)) as database:
        save_new_articles(database, [article("https://example.com/a")])

    with closing(open_database(path)) as database:
        assert save_new_articles(database, [article("https://example.com/a")]) == 0
