# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

import bisect
import functools
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from collections.abc import Sequence

    from .selection import SelectionCell
    from .store import Store, StoreItem


@dataclass(frozen=True)
class NoQuery:
    """The query is empty. Search is inactive."""


@dataclass(frozen=True)
class NoMatches:
    """The query matched no comment."""


@dataclass(frozen=True)
class Found:
    index: int
    current: int
    total: int


type SearchOutcome = NoQuery | NoMatches | Found

_LAST_LATIN_1_CHARACTER: Final = "\u00ff"
_MICRO_SIGN: Final = "\u00b5"
_DOTTED_CAPITAL_I: Final = "\u0130"
_DOTLESS_I: Final = "\u0131"
_LONG_S: Final = "\u017f"
_LAST_BMP_CHARACTER: Final = "\uffff"


def match_positions(query: str, text: str) -> list[int]:
    """Where the query matches in the text, as a flat list of start and end, counted in UTF-16 units as QML does."""
    if not query:
        return []
    positions = [position for match in _pattern(query).finditer(text) for position in match.span()]
    if not positions or max(text) <= _LAST_BMP_CHARACTER:
        return positions
    return [len(text[:position].encode("utf-16-le", "surrogatepass")) // 2 for position in positions]


@functools.lru_cache(maxsize=1)
def _pattern(query: str) -> re.Pattern[str]:
    # A match is one character for one character, differing only by case
    return re.compile(re.escape(query), re.IGNORECASE)


def _matching_rows(query: str, items: Sequence[StoreItem]) -> list[int]:
    search = _pattern(query).search
    # The micro sign matches the Greek mu, which lowercasing does not show
    if max(query) > _LAST_LATIN_1_CHARACTER or _MICRO_SIGN in query:
        return [row for row, item in enumerate(items) if search(item.comment.comment)]

    # Lowercasing decides a Latin-1 query several times faster than the pattern. Only three characters match one
    # of its characters without lowercasing to it: two match i, one matches s. A text holding one asks the pattern.
    needle = query.lower()
    has_i_or_s = "i" in needle or "s" in needle
    return [
        row
        for row, item in enumerate(items)
        if needle in (text := item.comment.comment).lower()
        or (
            has_i_or_s
            and not text.isascii()
            and (_DOTTED_CAPITAL_I in text or _DOTLESS_I in text or _LONG_S in text)
            and search(text) is not None
        )
    ]


class CommentSearchEngine:
    def __init__(self, store: Store, selection: SelectionCell) -> None:
        self._store = store
        self._selection = selection
        self._query = ""
        self._hits: list[int] | None = None

    def invalidate(self) -> None:
        self._hits = None

    def search(self, query: str, *, include_current_row: bool, top_down: bool) -> SearchOutcome:
        if not query:
            self._query = ""
            self._hits = None
            return NoQuery()

        query_changed = self._query != query
        if query_changed or self._hits is None:
            self._query = query
            self._hits = _matching_rows(query, self._store.snapshot())

        if not self._hits:
            return NoMatches()

        total = len(self._hits)

        if query_changed:
            return Found(index=self._hits[0], current=1, total=total)

        selected_index = self._selection.row

        if top_down:
            start = selected_index if include_current_row else selected_index + 1
            idx = bisect.bisect_left(self._hits, start)
            if idx >= total:
                idx = 0
        else:
            end = selected_index if include_current_row else selected_index - 1
            idx = bisect.bisect_right(self._hits, end) - 1
            if idx < 0:
                idx = total - 1

        return Found(index=self._hits[idx], current=idx + 1, total=total)
