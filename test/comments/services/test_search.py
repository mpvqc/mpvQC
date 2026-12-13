# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

import re
import sys
from types import SimpleNamespace
from typing import NamedTuple
from unittest.mock import Mock

import pytest
from hypothesis import given
from hypothesis import strategies as st

from mpvqc.comments.services import (
    CommentSearchEngine,
    Found,
    NoMatches,
    NoQuery,
    SearchOutcome,
    SelectionCell,
    StoreItem,
    match_positions,
)
from mpvqc.shared import Comment

_NO_SURROGATES = dict.fromkeys(range(0xD800, 0xE000))


def _comment(text: str, comment_type: str = "commentType") -> Comment:
    return Comment(time=0, comment_type=comment_type, comment=text)


def _items(comments: tuple[Comment, ...]) -> tuple[StoreItem, ...]:
    return tuple(StoreItem(comment=comment, seq=seq) for seq, comment in enumerate(comments))


@pytest.fixture
def store():
    texts = ("match", "wrap", "match", "wrap", "match", "wrap")
    return SimpleNamespace(snapshot=Mock(return_value=_items(tuple(_comment(text) for text in texts))))


@pytest.fixture
def selection() -> SelectionCell:
    cell = SelectionCell()
    cell.select(0)
    return cell


@pytest.fixture
def engine(store, selection):
    return CommentSearchEngine(store, selection)


def _search(engine: CommentSearchEngine, query: str) -> SearchOutcome:
    return engine.search(query, include_current_row=True, top_down=True)


def test_empty_query_returns_no_query(engine):
    assert _search(engine, "") == NoQuery()


def test_empty_query_forgets_previous_query(engine, selection):
    _search(engine, "match")
    _search(engine, "")
    selection.select(2)

    assert _search(engine, "match") == Found(index=0, current=1, total=3)


def test_no_match_returns_no_matches(engine):
    assert _search(engine, "miss") == NoMatches()


def test_first_hit_returned_on_new_query(engine):
    assert _search(engine, "match") == Found(index=0, current=1, total=3)


def test_new_query_top_anchored_even_when_top_down_false(engine):
    result = engine.search("match", include_current_row=True, top_down=False)
    assert result == Found(index=0, current=1, total=3)


def test_repeated_same_query_is_cached(engine, store):
    _search(engine, "match")
    _search(engine, "match")
    _search(engine, "match")

    assert store.snapshot.call_count == 1


def test_invalidate_drops_cache(engine, store):
    _search(engine, "match")
    engine.invalidate()
    _search(engine, "match")

    assert store.snapshot.call_count == 2


def test_next_wraps_forward(engine, selection):
    engine.search("wrap", include_current_row=True, top_down=True)
    selection.select(5)
    result = engine.search("wrap", include_current_row=False, top_down=True)

    assert result == Found(index=1, current=1, total=3)


class PreviousCase(NamedTuple):
    name: str
    query: str
    selected: int
    expected: Found


@pytest.mark.parametrize(
    "case",
    [
        PreviousCase(name="wraps backward", query="wrap", selected=1, expected=Found(index=5, current=3, total=3)),
        PreviousCase(name="from a hit", query="match", selected=2, expected=Found(index=0, current=1, total=3)),
        PreviousCase(name="from between hits", query="match", selected=3, expected=Found(index=2, current=2, total=3)),
    ],
    ids=lambda case: case.name,
)
def test_previous_lands_on_the_hit_before_the_selection(engine, selection, case: PreviousCase):
    engine.search(case.query, include_current_row=True, top_down=True)
    selection.select(case.selected)
    result = engine.search(case.query, include_current_row=False, top_down=False)

    assert result == case.expected


def _found_rows(comments: tuple[Comment, ...], query: str) -> list[int]:
    selection = SelectionCell()
    selection.select(0)
    engine = CommentSearchEngine(SimpleNamespace(snapshot=lambda: _items(comments)), selection)

    rows: list[int] = []
    outcome = engine.search(query, include_current_row=True, top_down=True)
    while isinstance(outcome, Found) and outcome.index not in rows:
        rows.append(outcome.index)
        selection.select(outcome.index)
        outcome = engine.search(query, include_current_row=False, top_down=True)
    return rows


class FoundRowsCase(NamedTuple):
    name: str
    comments: tuple[Comment, ...]
    query: str
    expected_rows: list[int]


@pytest.mark.parametrize(
    "case",
    [
        FoundRowsCase(
            name="finds an exact text match",
            comments=(_comment("needle"),),
            query="needle",
            expected_rows=[0],
        ),
        FoundRowsCase(
            name="does not find absent text",
            comments=(_comment("haystack"),),
            query="needle",
            expected_rows=[],
        ),
        FoundRowsCase(
            name="finds text in the middle of a comment",
            comments=(_comment("before needle after"),),
            query="needle",
            expected_rows=[0],
        ),
        FoundRowsCase(
            name="finds uppercase text with a lowercase query",
            comments=(_comment("STRASSE"),),
            query="strasse",
            expected_rows=[0],
        ),
        FoundRowsCase(
            name="finds lowercase text with an uppercase query",
            comments=(_comment("needle"),),
            query="NEEDLE",
            expected_rows=[0],
        ),
        FoundRowsCase(
            name="finds an uppercase umlaut with a lowercase one",
            comments=(_comment("Ä"),),
            query="ä",
            expected_rows=[0],
        ),
        FoundRowsCase(
            name="finds sharp s with capital sharp s",
            comments=(_comment("straße"),),
            query="ẞ",
            expected_rows=[0],
        ),
        FoundRowsCase(
            name="finds dotted capital i with i",
            comments=(_comment("İ"),),
            query="i",
            expected_rows=[0],
        ),
        FoundRowsCase(
            name="does not find sharp s with ss",
            comments=(_comment("straße"),),
            query="ss",
            expected_rows=[],
        ),
        FoundRowsCase(
            name="does not find sharp s with SS",
            comments=(_comment("straße"),),
            query="STRASSE",
            expected_rows=[],
        ),
        FoundRowsCase(
            name="does not find SS with sharp s",
            comments=(_comment("STRASSE"),),
            query="ß",
            expected_rows=[],
        ),
        FoundRowsCase(
            name="does not match the comment type",
            comments=(_comment("unrelated text", comment_type="needle"),),
            query="needle",
            expected_rows=[],
        ),
        FoundRowsCase(
            name="treats whitespace as a literal query",
            comments=(_comment("contains a space"), _comment("nospace")),
            query=" ",
            expected_rows=[0],
        ),
        FoundRowsCase(
            name="finds matching rows in ascending order",
            comments=(
                _comment("needle first"),
                _comment("miss"),
                _comment("needle third"),
                _comment("needle fourth"),
            ),
            query="needle",
            expected_rows=[0, 2, 3],
        ),
    ],
    ids=lambda case: case.name,
)
def test_search_finds_rows_whose_text_differs_from_the_query_only_by_case(case: FoundRowsCase):
    assert _found_rows(case.comments, case.query) == case.expected_rows


# Weighted toward characters whose case mapping is irregular, and toward ASCII
_texts = st.text(
    alphabet=st.one_of(
        st.sampled_from(
            "aAsSiIkK \u00df\u1e9e\u0130\u0131\u017f\u212a\u00e4\u00c4\u00b5\u03bc\u039c\u03c3\u03c2\u03a3\u0307\U0001f600"
        ),
        st.characters(),
    )
)


@given(texts=st.lists(_texts, max_size=5), query=_texts)
def test_search_finds_a_row_exactly_when_it_has_match_positions(texts: list[str], query: str):
    comments = tuple(_comment(text) for text in texts)

    expected_rows = [row for row, text in enumerate(texts) if match_positions(query, text)]

    assert _found_rows(comments, query) == expected_rows


def test_search_agrees_with_match_positions_on_every_character_a_latin_1_query_could_find():
    every_character = "".join(chr(code_point) for code_point in range(sys.maxunicode + 1)).translate(_NO_SURROGATES)
    latin_1 = "".join(chr(code_point) for code_point in range(0x100))
    matched = set(re.findall(f"[{re.escape(latin_1)}]", every_character, re.IGNORECASE))
    lowercased = {character for character in every_character if min(character.lower()) in latin_1}
    characters = sorted(matched | lowercased)
    comments = tuple(_comment(character) for character in characters)

    for query in latin_1:
        expected_rows = [row for row, character in enumerate(characters) if match_positions(query, character)]

        assert _found_rows(comments, query) == expected_rows, f"query {query!r}"


class PositionsCase(NamedTuple):
    name: str
    query: str
    text: str
    expected: list[int]


@pytest.mark.parametrize(
    "case",
    [
        PositionsCase(name="start and end of one match", query="needle", text="a needle", expected=[2, 8]),
        PositionsCase(name="every match in order", query="b", text="abab", expected=[1, 2, 3, 4]),
        PositionsCase(name="matches do not overlap", query="aa", text="aaa", expected=[0, 2]),
        PositionsCase(name="query is literal", query="a.c", text="abc a.c", expected=[4, 7]),
        PositionsCase(name="no match", query="needle", text="haystack", expected=[]),
        PositionsCase(name="empty query", query="", text="haystack", expected=[]),
        PositionsCase(name="differs by case", query="strasse", text="STRASSE", expected=[0, 7]),
        PositionsCase(name="umlaut differs by case", query="ä", text="Ä", expected=[0, 1]),
        PositionsCase(name="capital sharp s finds sharp s", query="ẞ", text="straße", expected=[4, 5]),
        PositionsCase(name="i finds dotted capital i", query="i", text="İ", expected=[0, 1]),
        PositionsCase(name="ss does not find sharp s", query="ss", text="straße", expected=[]),
        PositionsCase(name="SS does not find sharp s", query="STRASSE", text="straße", expected=[]),
        PositionsCase(name="sharp s does not find SS", query="ß", text="STRASSE", expected=[]),
        PositionsCase(name="counts an emoji before as two", query="b", text="a😀b", expected=[3, 4]),
        PositionsCase(name="counts an emoji inside as two", query="😀b", text="a😀b😀", expected=[1, 4]),
    ],
    ids=lambda case: case.name,
)
def test_match_positions_are_utf16_spans_of_matches_differing_only_by_case(case: PositionsCase):
    assert match_positions(case.query, case.text) == case.expected
