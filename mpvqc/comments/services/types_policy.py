# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

from dataclasses import dataclass, replace

import inject
from PySide6.QtCore import QObject, Signal, Slot

from .rules import FALLBACK_COMMENT_TYPE
from .service import CommentsService
from .settings import CommentsSettingsService


@dataclass(frozen=True)
class CommentTypesPolicyInputs:
    configured_comment_types: frozenset[str]
    distinct_comment_types: frozenset[str]
    use_comment_types: bool


@dataclass(frozen=True)
class CommentTypesPolicyProps:
    displayable_comment_types: frozenset[str]
    type_column_shown: bool


def derive_comment_types_policy_props(inputs: CommentTypesPolicyInputs) -> CommentTypesPolicyProps:
    return CommentTypesPolicyProps(
        displayable_comment_types=inputs.configured_comment_types | inputs.distinct_comment_types,
        type_column_shown=inputs.use_comment_types or bool(inputs.distinct_comment_types - {FALLBACK_COMMENT_TYPE}),
    )


class CommentTypesPolicyService(QObject):
    _comments = inject.attr(CommentsService)
    _settings = inject.attr(CommentsSettingsService)

    displayable_comment_types_changed = Signal(frozenset)
    type_column_shown_changed = Signal(bool)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._inputs = CommentTypesPolicyInputs(
            configured_comment_types=frozenset(self._settings.comment_types),
            distinct_comment_types=self._comments.distinct_comment_types,
            use_comment_types=self._settings.use_comment_types,
        )
        self._props = derive_comment_types_policy_props(self._inputs)

        self._settings.comment_types_changed.connect(self._fold_configured_comment_types)
        self._settings.use_comment_types_changed.connect(self._fold_use_comment_types)
        self._comments.comments_changed.connect(self._fold_distinct_comment_types)

    @property
    def displayable_comment_types(self) -> frozenset[str]:
        return self._props.displayable_comment_types

    @property
    def type_column_shown(self) -> bool:
        return self._props.type_column_shown

    @Slot(list)
    def _fold_configured_comment_types(self, value: list[str]) -> None:
        self._update(replace(self._inputs, configured_comment_types=frozenset(value)))

    @Slot(bool)
    def _fold_use_comment_types(self, value: bool) -> None:
        self._update(replace(self._inputs, use_comment_types=value))

    # Trigger fold: comments_changed carries no payload. It refires on every change to the comments, and
    # most of them leave the distinct comment types as they are
    @Slot()
    def _fold_distinct_comment_types(self) -> None:
        inputs = replace(self._inputs, distinct_comment_types=self._comments.distinct_comment_types)
        if inputs == self._inputs:
            return
        self._update(inputs)

    def _update(self, inputs: CommentTypesPolicyInputs) -> None:
        self._inputs = inputs
        new, old = derive_comment_types_policy_props(inputs), self._props
        if new == old:
            return
        self._props = new
        if new.displayable_comment_types != old.displayable_comment_types:
            self.displayable_comment_types_changed.emit(new.displayable_comment_types)
        if new.type_column_shown != old.type_column_shown:
            self.type_column_shown_changed.emit(new.type_column_shown)
