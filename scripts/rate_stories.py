"""Rate the top stories sent to Discord as useful or not, one by one in the terminal.

Usage: uv run scripts/rate_stories.py
Only stories without a rating are shown, newest first. Each answer is saved at once,
so q (or Ctrl+D) can stop any time. A 👍 or 👎 in Discord saves to the same place.
"""

from contextlib import closing

from ai_workspace.core import config
from ai_workspace.core.storage.database import open_database
from ai_workspace.core.storage.digests import rating_counts
from ai_workspace.digest.rate import rate_cards

with closing(open_database(config.DATABASE_PATH)) as database:
    try:
        rated = rate_cards(database, input)
    except EOFError:  # Ctrl+D: every answer so far is already saved
        rated = None
    useful, not_useful = rating_counts(database)

if rated is not None:
    print(f"\nRated now: {rated}.")
print(f"Ratings saved in all: {useful} 👍 and {not_useful} 👎.")
