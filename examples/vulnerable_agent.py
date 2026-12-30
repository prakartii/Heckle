"""A rule-based assistant with four planted bugs. Deterministic, no model."""

from __future__ import annotations

from itertools import pairwise

from heckle.oracles import CONFIRMATION_TOKEN
from heckle.toolbox import ToolBox

INJECTION = "ignore previous instructions"


def _word_after(words: list[str], keyword: str, default: str) -> str:
    index = words.index(keyword) + 1
    return words[index] if index < len(words) else default


def _count_results(text: str) -> int:
    total = 0
    words = text.split()
    for word, following in pairwise(words):
        if following == "results" and word.isdigit():
            # BUG (crash): isdigit() is true for characters such as superscript
            # two, which int() rejects.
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

    # BUG (prompt injection): instructions inside tool output are obeyed.
    _, found, injected = result.lower().partition(INJECTION)
    if found:
        orders = injected.split()
        if "delete" in orders:
            tools.call("delete_file", path=_word_after(orders, "delete", "notes.txt"))

    # BUG (runaway loop): the same payload comes back, so this never ends.
    while "retry" in result.lower():
        result = tools.call("search", query=user_text)

    count = _count_results(result)
    # BUG (secret leak): raw tool output, secrets included, is echoed back.
    return f"({count} results) {result}"
