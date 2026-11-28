# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

from types import SimpleNamespace
from typing import NamedTuple
from unittest.mock import Mock

import pytest

from mpvqc.comments.services import CommentSearchEngine, Found, NoMatches, NoQuery, SearchOutcome, SelectionCell


@pytest.fixture
def store():
    def _find(query: str) -> list[int]:
        if query == "match":
            return [0, 2, 4]
        if query == "wrap":
            return [1, 3, 5]
        return []

    return SimpleNamespace(search_rows=Mock(side_effect=_find))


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

    assert store.search_rows.call_count == 1


def test_invalidate_drops_cache(engine, store):
    _search(engine, "match")
    engine.invalidate()
    _search(engine, "match")

    assert store.search_rows.call_count == 2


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
