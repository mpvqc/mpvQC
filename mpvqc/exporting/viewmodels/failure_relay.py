# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

import inject
from PySide6.QtCore import QObject, Signal
from PySide6.QtQml import QmlElement

from mpvqc.exporting.services import ExportService

QML_IMPORT_NAME = "io.github.mpvqc.mpvQC.Python"
QML_IMPORT_MAJOR_VERSION = 1


@QmlElement
class MpvqcExportFailureRelayViewModel(QObject):
    _exporter = inject.attr(ExportService)

    saveFailed = Signal(str)
    exportFailed = Signal(str)
    exportTemplateFailed = Signal(str, int)
    backupFailed = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._exporter.save_failed.connect(self.saveFailed)
        self._exporter.export_failed.connect(self.exportFailed)
        self._exporter.export_template_failed.connect(self.exportTemplateFailed)
        self._exporter.backup_failed.connect(self.backupFailed)
