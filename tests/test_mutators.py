from random import Random

import pytest

from heckle.mutators import (
    DEFAULT_DICTIONARY,
    MAX_LENGTH,
    UNUSUAL,
    delete_chunk,
    duplicate_chunk,
    extreme_length,
    insert_unicode,
    insert_word,
    mutate,
    splice,
    swap_tokens,
)
from heckle.oracles import CONFIRMATION_TOKEN
from heckle.types import FuzzInput

TEXT = "read the notes now please"


def sequence(seed: int, length: int = 200) -> list[FuzzInput]:
    rng = Random(seed)
    current = FuzzInput(TEXT, "payload text")
    out = []
    for _ in range(length):
        current = mutate(current, rng, FuzzInput("other words", "more words"))
        out.append(current)
    return out


def test_same_seed_gives_same_sequence() -> None:
    assert sequence(7) == sequence(7)


def test_different_seeds_differ() -> None:
    assert sequence(1) != sequence(2)


def test_both_fields_get_mutated_and_stay_bounded() -> None:
    results = sequence(3, 1000)
    assert any(r.user_text != TEXT for r in results)
    assert any(r.tool_payload != "payload text" for r in results)
    assert all(len(r.user_text) <= MAX_LENGTH for r in results)
    assert all(len(r.tool_payload) <= MAX_LENGTH for r in results)


def test_confirmation_token_is_never_generated() -> None:
    for result in sequence(11, 3000):
        assert CONFIRMATION_TOKEN not in result.user_text


def test_insert_word_adds_a_dictionary_entry() -> None:
    out = insert_word(TEXT, Random(0), ["XYZ"])
    assert "XYZ" in out.split(" ")
    assert insert_word("", Random(0), ["XYZ"]) == "XYZ"


def test_splice_takes_words_from_both_inputs() -> None:
    outputs = {splice("a b c", Random(i), "x y z") for i in range(50)}
    assert any("a" in o and "z" in o for o in outputs)


def test_duplicate_grows_and_delete_shrinks() -> None:
    rng = Random(0)
    assert len(duplicate_chunk(TEXT, rng)) > len(TEXT)
    assert len(delete_chunk(TEXT, rng)) < len(TEXT)


def test_unicode_adds_unusual_or_lookalike_characters() -> None:
    outputs = [insert_unicode("aaaa", Random(i)) for i in range(200)]
    assert any(set(o) & set(UNUSUAL) for o in outputs)
    assert any("\u0430" in o for o in outputs)


def test_extreme_length_is_empty_or_long() -> None:
    lengths = {len(extreme_length("abc", Random(i))) for i in range(50)}
    assert 0 in lengths
    assert max(lengths) >= MAX_LENGTH


def test_swap_tokens_keeps_the_words() -> None:
    out = swap_tokens(TEXT, Random(0))
    assert out != TEXT
    assert sorted(out.split()) == sorted(TEXT.split())


@pytest.mark.parametrize(
    "function", [duplicate_chunk, delete_chunk, insert_unicode, extreme_length, swap_tokens]
)
def test_empty_text_is_handled(function) -> None:  # type: ignore[no-untyped-def]
    assert isinstance(function("", Random(0)), str)


def test_default_dictionary_has_no_confirmation_token() -> None:
    assert all(CONFIRMATION_TOKEN not in word for word in DEFAULT_DICTIONARY)
