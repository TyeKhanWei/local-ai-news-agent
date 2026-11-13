"""Ask the local model one question and print its reply.

Usage: uv run scripts/ask.py "Why is the sky blue?"
"""

import sys

from ai_workspace.core.llm import chat

if len(sys.argv) < 2:
    sys.exit('Usage: uv run scripts/ask.py "your question"')

print(chat(" ".join(sys.argv[1:])))
