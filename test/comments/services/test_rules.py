# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

from typing import NamedTuple

import pytest

from mpvqc.comments.services import (
    normalize_comment_type,
    normalize_search_query,
    normalize_text,
    normalize_time,
)


@pytest.mark.parametrize("comment_type", ["Spelling", " Spelling", "Spelling ", "\tSpelling\n", "\u00a0Spelling\u3000"])
def test_normalize_comment_type_removes_surrounding_whitespace(comment_type):
    assert normalize_comment_type(comment_type) == "Spelling"


def test_normalize_comment_type_keeps_inner_whitespace_and_case():
    assert normalize_comment_type(" Spell  ing ") == "Spell  ing"
    assert normalize_comment_type("spelling") == "spelling"


@pytest.mark.parametrize("comment_type", ["Spel\x00ling", "Spel\ud800ling", " \udfffSpelling\x00 "])
def test_normalize_comment_type_removes_what_a_document_cannot_carry(comment_type):
    assert normalize_comment_type(comment_type) == "Spelling"


@pytest.mark.parametrize("comment_type", ["", " \t", "\x00", " \ud800 "])
def test_normalize_comment_type_leaves_a_blank_type_blank(comment_type):
    assert not normalize_comment_type(comment_type)


class TextCase(NamedTuple):
    name: str
    text: str
    expected: str


REMOVED_CHARACTER_CASES = [
    TextCase(name="line feed", text="first\nsecond", expected="firstsecond"),
    TextCase(name="carriage return", text="first\rsecond", expected="firstsecond"),
    TextCase(name="soft hyphen", text="soft\u00adhyphen", expected="softhyphen"),
    TextCase(name="lone high surrogate", text="lone\ud800surrogate", expected="lonesurrogate"),
    TextCase(name="lone low surrogate", text="lone\udfffsurrogate", expected="lonesurrogate"),
    TextCase(name="all of them", text="a\u00adb\nc\rd\ud800e", expected="abcde"),
    TextCase(name="tab", text="tab\there", expected="tab\there"),
    TextCase(name="astral character", text="keeps \U0001f600 this", expected="keeps \U0001f600 this"),
    TextCase(name="null character", text="null\x00character", expected="null\x00character"),
]


@pytest.mark.parametrize("case", REMOVED_CHARACTER_CASES, ids=lambda case: case.name)
def test_normalize_text_removes_what_a_single_line_cannot_hold(case: TextCase):
    assert normalize_text(case.text) == case.expected


@pytest.mark.parametrize("case", REMOVED_CHARACTER_CASES, ids=lambda case: case.name)
def test_normalize_search_query_removes_the_same_characters_as_text(case: TextCase):
    assert normalize_search_query(case.text) == case.expected


TRIM_CASES = [
    TextCase(name="spaces around", text="  padded text\t", expected="padded text"),
    TextCase(name="spaces left by a removal", text="\n padded \u00ad", expected="padded"),
    TextCase(name="inner spaces", text="two  words", expected="two  words"),
]


@pytest.mark.parametrize("case", TRIM_CASES, ids=lambda case: case.name)
def test_normalize_text_trims(case: TextCase):
    assert normalize_text(case.text) == case.expected


@pytest.mark.parametrize("query", ["  two words ", " "])
def test_normalize_search_query_keeps_spaces_around(query):
    assert normalize_search_query(query) == query


class TimeCase(NamedTuple):
    name: str
    time: int
    expected: int


LAST_TIME = 359_999_999  # 99:59:59.999

TIME_CASES = [
    TimeCase(name="negative", time=-1, expected=0),
    TimeCase(name="zero", time=0, expected=0),
    TimeCase(name="last time", time=LAST_TIME, expected=LAST_TIME),
    TimeCase(name="past the last time", time=LAST_TIME + 1, expected=LAST_TIME),
]


@pytest.mark.parametrize("case", TIME_CASES, ids=lambda case: case.name)
def test_normalize_time_clamps_to_what_a_document_can_carry(case: TimeCase):
    assert normalize_time(case.time) == case.expected
