# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

import inject
from PySide6.QtCore import Property, QObject, QPoint, Signal, Slot
from PySide6.QtGui import QCursor
from PySide6.QtQml import QmlElement

from mpvqc.comments.services import CommentsSettingsService
from mpvqc.player.services import PlayerService

QML_IMPORT_NAME = "io.github.mpvqc.mpvQC.Python"
QML_IMPORT_MAJOR_VERSION = 1


@QmlElement
class MpvqcCommentNewCommentMenuViewModel(QObject):
    _player = inject.attr(PlayerService)
    _settings = inject.attr(CommentsSettingsService)

    commentTypesChanged = Signal(list)
    useCommentTypesChanged = Signal(bool)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._settings.comment_types_changed.connect(self.commentTypesChanged)
        self._settings.use_comment_types_changed.connect(self.useCommentTypesChanged)

    # pyrefly: ignore [bad-argument-type]
    @Property("QStringList", notify=commentTypesChanged)
    def commentTypes(self) -> list[str]:
        return self._settings.comment_types

    @Property(bool, notify=useCommentTypesChanged)
    def useCommentTypes(self) -> bool:
        return self._settings.use_comment_types

    @Slot(result=QPoint)
    def cursorPosition(self) -> QPoint:
        return QCursor.pos()

    @Slot()
    def pausePlayer(self) -> None:
        self._player.pause()
