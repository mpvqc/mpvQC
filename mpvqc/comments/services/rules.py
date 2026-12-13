# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

import re
from typing import Final

from PySide6.QtCore import QT_TRANSLATE_NOOP

from mpvqc.shared import MILLISECONDS_PER_SECOND, SECONDS_PER_HOUR, Comment

FALLBACK_COMMENT_TYPE = str(QT_TRANSLATE_NOOP("CommentTypes", "Note"))

# The document format caps times at two hour digits
_MAX_TIME: Final = (99 * SECONDS_PER_HOUR + 59 * 60 + 59) * MILLISECONDS_PER_SECOND + 999

_LINE_BREAKS: Final = "\n\r"
_SOFT_HYPHEN: Final = "\u00ad"
_LONE_SURROGATES: Final = "\ud800-\udfff"

_LINE_BREAK_PATTERN = re.compile(f"[{_LINE_BREAKS}]")
# Qt cuts a translated string at its first null character, so a type holding one is written short or blank
_FORBIDDEN_TYPE_PATTERN = re.compile(f"[\x00{_LONE_SURROGATES}]")
_FORBIDDEN_TEXT_PATTERN = re.compile(f"[{_LINE_BREAKS}{_SOFT_HYPHEN}{_LONE_SURROGATES}]")


def normalize_comment(comment: Comment) -> Comment:
    return Comment(
        time=normalize_time(comment.time),
        comment_type=comment_type_or_fallback(comment.comment_type),
        comment=normalize_text(comment.comment),
    )


def normalize_time(time: int) -> int:
    return max(0, min(time, _MAX_TIME))


def comment_type_or_fallback(comment_type: str) -> str:
    return normalize_comment_type(comment_type) or FALLBACK_COMMENT_TYPE


def normalize_comment_type(comment_type: str) -> str:
    return _FORBIDDEN_TYPE_PATTERN.sub("", comment_type).strip()


def normalize_text(text: str) -> str:
    return _FORBIDDEN_TEXT_PATTERN.sub("", text).strip()


# Not trimmed, or a space could not be typed between two words
def normalize_search_query(query: str) -> str:
    return _FORBIDDEN_TEXT_PATTERN.sub("", query)


def is_single_line(text: str) -> bool:
    return _LINE_BREAK_PATTERN.search(text) is None
