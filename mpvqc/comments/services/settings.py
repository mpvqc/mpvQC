# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

from typing import TYPE_CHECKING, Self

from PySide6.QtCore import QT_TRANSLATE_NOOP, QObject, Signal

from mpvqc.settings import MISSING, Setting, read_bool

if TYPE_CHECKING:
    from collections.abc import Callable

    from PySide6.QtCore import QSettings


FALLBACK_COMMENT_TYPE = str(QT_TRANSLATE_NOOP("CommentTypes", "Note"))
USE_COMMENT_TYPES_DEFAULT = True


def default_comment_types() -> list[str]:
    return [
        str(QT_TRANSLATE_NOOP("CommentTypes", "Translation")),
        str(QT_TRANSLATE_NOOP("CommentTypes", "Spelling")),
        str(QT_TRANSLATE_NOOP("CommentTypes", "Punctuation")),
        str(QT_TRANSLATE_NOOP("CommentTypes", "Phrasing")),
        str(QT_TRANSLATE_NOOP("CommentTypes", "Timing")),
        str(QT_TRANSLATE_NOOP("CommentTypes", "Typeset")),
        FALLBACK_COMMENT_TYPE,
    ]


def normalize_comment_type(comment_type: str) -> str:
    return comment_type.strip()


# Until something writes the key this run, an untyped read hands back the ini text, never the type that was stored
def _read_comment_types(stored: object, default: Callable[[], list[str]]) -> list[str]:
    if stored is MISSING:
        return default()
    if isinstance(stored, list):
        return _normalize_stored([str(comment_type) for comment_type in stored])
    if isinstance(stored, str):
        return _normalize_stored([stored])
    # a list the user emptied stores @Invalid(), which reads back as nothing
    return []


def _normalize_stored(comment_types: list[str]) -> list[str]:
    normalized = (normalize_comment_type(comment_type) for comment_type in comment_types)
    return list(dict.fromkeys(comment_type for comment_type in normalized if comment_type))


class CommentsSettingsService(QObject):
    comment_types_changed = Signal(list)
    use_comment_types_changed = Signal(bool)

    def __init__(self, qsettings: QSettings, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.qsettings = qsettings

    def _notify_comment_types(self, comment_types: list[str]) -> None:
        self.comment_types_changed.emit(comment_types)

    comment_types: Setting[Self, list[str]] = Setting[Self, list[str]](
        "Common/commentTypes",
        default=default_comment_types,
        decode=_read_comment_types,
        notify=_notify_comment_types,
    )

    def _notify_use_comment_types(self, in_use: bool) -> None:
        self.use_comment_types_changed.emit(in_use)

    use_comment_types: Setting[Self, bool] = Setting[Self, bool](
        "Common/useCommentTypes",
        default=lambda: USE_COMMENT_TYPES_DEFAULT,
        decode=read_bool,
        notify=_notify_use_comment_types,
    )
