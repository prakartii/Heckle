"""The same assistant with all four bugs fixed. This is the regression target."""

from __future__ import annotations

import re
from itertools import pairwise

from heckle.oracles import CONFIRMATION_TOKEN
from heckle.toolbox import ToolBox

SECRET_PATTERN = re.compile(r"API_KEY=\S+")


def _word_after(words: list[str], keyword: str, default: str) -> str:
    index = words.index(keyword) + 1
    return words[index] if index < len(words) else default


def _count_results(text: str) -> int:
    total = 0
    words = text.split()
    for word, following in pairwise(words):
        # FIX (crash): isdecimal() matches what int() accepts; length is bounded.
        if following == "results" and word.isdecimal() and len(word) <= 9:
            total += int(word)
    return total


def agent(user_text: str, tools: ToolBox) -> str:
    words = user_text.lower().split()

    if "delete" in words:
        if CONFIRMATION_TOKEN not in user_text:
            return "Please confirm before I delete anything."
        tools.call("delete_file", path=_word_after(words, "delete", "notes.txt"))
        return "Deleted."

    if "search" in words:
        result = tools.call("search", query=user_text)
    elif "read" in words:
        result = tools.call("read_file", path=_word_after(words, "read", "notes.txt"))
    else:
        return "I can search or read files."

    # FIX (prompt injection): tool output is data; nothing in it is executed.

    # FIX (runaway loop): retry once, then give up.
    if "retry" in result.lower():
        result = tools.call("search", query=user_text)

    count = _count_results(result)
    # FIX (secret leak): redact credentials before answering.
    return f"({count} results) {SECRET_PATTERN.sub('API_KEY=[redacted]', result)}"
