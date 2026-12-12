// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick

import io.github.mpvqc.mpvQC.Components
import io.github.mpvqc.mpvQC.Python

MpvqcOverlayLoader {
    id: root
    objectName: "messageBoxLoader"

    readonly property var _urlsByKind: ({
            [MpvqcMessageBoxKind.MessageBoxKind.CUSTOM_EXPORT]: Qt.resolvedUrl("MpvqcCustomExportMessageBox.qml"),
            [MpvqcMessageBoxKind.MessageBoxKind.QUIT]: Qt.resolvedUrl("MpvqcQuitMessageBox.qml"),
            [MpvqcMessageBoxKind.MessageBoxKind.RESET]: Qt.resolvedUrl("MpvqcResetMessageBox.qml"),
            [MpvqcMessageBoxKind.MessageBoxKind.VERSION_CHECK]: Qt.resolvedUrl("MpvqcVersionCheckMessageBox.qml")
        })

    function openMessageBox(kind: int): void {
        root.open(root._urlsByKind[kind]);
    }

    function openSaveErrorMessageBox(reason: string): void {
        root.open(Qt.resolvedUrl("MpvqcSaveErrorMessageBox.qml"), {
            reason: reason
        });
    }

    function openExportErrorMessageBox(reason: string): void {
        root.open(Qt.resolvedUrl("MpvqcExportErrorMessageBox.qml"), {
            reason: reason
        });
    }

    function openExportTemplateErrorMessageBox(errorMessage: string, errorLine: int): void {
        root.open(Qt.resolvedUrl("MpvqcExportTemplateErrorMessageBox.qml"), {
            errorMessage: errorMessage,
            errorLine: errorLine
        });
    }

    function openBackupErrorMessageBox(reason: string): void {
        root.open(Qt.resolvedUrl("MpvqcBackupErrorMessageBox.qml"), {
            reason: reason
        });
    }
}
