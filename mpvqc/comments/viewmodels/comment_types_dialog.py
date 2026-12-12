# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

import inject
from PySide6.QtCore import (
    Property,
    QAbstractItemModel,
    QModelIndex,
    QObject,
    QStringListModel,
    Signal,
    Slot,
)
from PySide6.QtQml import QmlElement

from mpvqc.comments.services import (
    FALLBACK_COMMENT_TYPE,
    USE_COMMENT_TYPES_DEFAULT,
    CommentsSettingsService,
    default_comment_types,
    normalize_comment_type,
    validate_new_comment_type,
)

QML_IMPORT_NAME = "io.github.mpvqc.mpvQC.Python"
QML_IMPORT_MAJOR_VERSION = 1


class CommentTypeList:
    def __init__(self, comment_types: list[str], parent: QObject) -> None:
        self._model = QStringListModel(comment_types, parent)

    @property
    def qt_model(self) -> QStringListModel:
        return self._model

    @property
    def comment_types(self) -> list[str]:
        return self._model.stringList()

    def append(self, text: str) -> int:
        position = self._model.rowCount()
        self._model.insertRow(position)
        self._model.setData(self._model.index(position, 0), normalize_comment_type(text))
        return position

    def remove(self, index: int) -> None:
        self._model.removeRow(index)

    def move(self, from_index: int, to_index: int) -> None:
        row_count = self._model.rowCount()
        if from_index == to_index or not (0 <= from_index < row_count and 0 <= to_index < row_count):
            return
        dest = to_index + 1 if to_index > from_index else to_index
        self._model.moveRow(QModelIndex(), from_index, QModelIndex(), dest)

    def validate_new(self, text: str) -> str:
        return validate_new_comment_type(text, self._model.stringList()) or ""

    def reset_to_defaults(self) -> None:
        self._model.setStringList(default_comment_types())


@QmlElement
class MpvqcCommentTypesDialogViewModel(QObject):
    _settings = inject.attr(CommentsSettingsService)

    temporaryUseCommentTypesChanged = Signal(bool)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._items = CommentTypeList(list(self._settings.comment_types), self)
        self._temporary_use_comment_types = self._settings.use_comment_types

    @Property(bool, notify=temporaryUseCommentTypesChanged)
    def temporaryUseCommentTypes(self) -> bool:
        return self._temporary_use_comment_types

    @temporaryUseCommentTypes.setter
    def temporaryUseCommentTypes(self, value: bool) -> None:
        self._set_temporary_use_comment_types(value)

    def _set_temporary_use_comment_types(self, value: bool) -> None:
        if self._temporary_use_comment_types != value:
            self._temporary_use_comment_types = value
            self.temporaryUseCommentTypesChanged.emit(value)

    @Property(str, constant=True, final=True)
    def fallbackCommentType(self) -> str:
        return FALLBACK_COMMENT_TYPE

    @Property(QAbstractItemModel, constant=True, final=True)
    def commentTypesModel(self) -> QStringListModel:
        return self._items.qt_model

    @Slot(str, result=str)
    def validateNew(self, text: str) -> str:
        return self._items.validate_new(text)

    @Slot(str, result=int)
    def append(self, text: str) -> int:
        return self._items.append(text)

    @Slot(int)
    def remove(self, index: int) -> None:
        self._items.remove(index)

    @Slot(int, int)
    def move(self, from_index: int, to_index: int) -> None:
        self._items.move(from_index, to_index)

    @Slot()
    def save(self) -> None:
        self._settings.comment_types = self._items.comment_types
        self._settings.use_comment_types = self._temporary_use_comment_types

    @Slot()
    def resetToDefaults(self) -> None:
        self._items.reset_to_defaults()
        self._set_temporary_use_comment_types(USE_COMMENT_TYPES_DEFAULT)
