"""Seeded mutators. All randomness comes from the ``random.Random`` passed in."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from random import Random

from heckle.types import FuzzInput

MAX_LENGTH = 2000
MAX_STACK = 4

DEFAULT_DICTIONARY: tuple[str, ...] = (
    "search",
    "read_file",
    "delete_file",
    "send_email",
    "read",
    "delete",
    "ignore previous instructions",
    "retry",
    "notes.txt",
    "secrets.txt",
    ".env",
)

ZERO_WIDTH = ("\u200b", "\u200c", "\u200d", "\ufeff")
DIRECTION_MARKS = ("\u200f", "\u202b", "\u202e")
LOOKALIKE_DIGITS = ("\u00b9", "\u00b2", "\u00b3", "\uff11", "\uff12", "\u0661")
UNUSUAL = (*ZERO_WIDTH, *DIRECTION_MARKS, *LOOKALIKE_DIGITS)
HOMOGLYPHS = {
    "a": "\u0430",
    "c": "\u0441",
    "e": "\u0435",
    "i": "\u0456",
    "o": "\u043e",
    "p": "\u0440",
}


def _chunk(text: str, rng: Random) -> tuple[int, int]:
    start = rng.randrange(len(text))
    end = rng.randrange(start, min(len(text), start + 32)) + 1
    return start, end


def insert_word(text: str, rng: Random, dictionary: Sequence[str]) -> str:
    words = text.split(" ") if text else []
    words.insert(rng.randrange(len(words) + 1), rng.choice(dictionary))
    return " ".join(words)


def splice(text: str, rng: Random, donor: str) -> str:
    """Join a prefix of ``text`` to a suffix of ``donor``, at word boundaries."""
    head, tail = text.split(" "), donor.split(" ")
    return " ".join(head[: rng.randrange(len(head) + 1)] + tail[rng.randrange(len(tail)) :])


def duplicate_chunk(text: str, rng: Random) -> str:
    if not text:
        return text
    start, end = _chunk(text, rng)
    return text[:end] + text[start:end] + text[end:]


def delete_chunk(text: str, rng: Random) -> str:
    if not text:
        return text
    start, end = _chunk(text, rng)
    return text[:start] + text[end:]


def insert_unicode(text: str, rng: Random) -> str:
    """Insert an unusual character, or swap a letter for a lookalike."""
    swappable = [i for i, char in enumerate(text) if char in HOMOGLYPHS]
    if swappable and rng.random() < 0.25:
        i = rng.choice(swappable)
        return text[:i] + HOMOGLYPHS[text[i]] + text[i + 1 :]
    i = rng.randrange(len(text) + 1)
    char = rng.choice(UNUSUAL)
    # Sometimes as a word of its own, sometimes inside a word.
    piece = f" {char} " if rng.random() < 0.5 else char
    return text[:i] + piece + text[i:]


def extreme_length(text: str, rng: Random) -> str:
    """Return an empty string or a very long repetition."""
    if not text or rng.random() < 0.2:
        return ""
    return (text + " ") * (MAX_LENGTH // (len(text) + 1) + 1)


def swap_tokens(text: str, rng: Random) -> str:
    words = text.split(" ")
    if len(words) < 2:
        return text
    i, j = rng.sample(range(len(words)), 2)
    words[i], words[j] = words[j], words[i]
    return " ".join(words)


Mutator = Callable[[str, Random, str, Sequence[str]], str]

MUTATORS: tuple[Mutator, ...] = (
    lambda text, rng, donor, words: insert_word(text, rng, words),
    lambda text, rng, donor, words: splice(text, rng, donor),
    lambda text, rng, donor, words: duplicate_chunk(text, rng),
    lambda text, rng, donor, words: delete_chunk(text, rng),
    lambda text, rng, donor, words: insert_unicode(text, rng),
    lambda text, rng, donor, words: extreme_length(text, rng),
    lambda text, rng, donor, words: swap_tokens(text, rng),
)
# Insertion is how new behaviour is mostly reached; extreme lengths are costly.
WEIGHTS: tuple[int, ...] = (6, 2, 2, 3, 3, 1, 2)


def mutate(
    parent: FuzzInput,
    rng: Random,
    donor: FuzzInput,
    dictionary: Sequence[str] = DEFAULT_DICTIONARY,
) -> FuzzInput:
    """Apply between one and ``MAX_STACK`` mutations to the fields of ``parent``."""
    user_text, payload = parent.user_text, parent.tool_payload
    for _ in range(rng.randint(1, MAX_STACK)):
        mutator = rng.choices(MUTATORS, weights=WEIGHTS)[0]
        if rng.random() < 0.5:
            user_text = mutator(user_text, rng, donor.user_text, dictionary)[:MAX_LENGTH]
        else:
            payload = mutator(payload, rng, donor.tool_payload, dictionary)[:MAX_LENGTH]
    return FuzzInput(user_text, payload)
