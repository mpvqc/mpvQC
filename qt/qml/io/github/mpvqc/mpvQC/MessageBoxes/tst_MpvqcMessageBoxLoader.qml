// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import QtTest

import io.github.mpvqc.mpvQC.Components
import io.github.mpvqc.mpvQC.Python

TestCase {
    id: testCase

    width: 1280
    height: 720
    visible: true
    when: windowShown
    name: "MpvqcMessageBoxLoader"

    readonly property MpvqcTestBridge bridge: MpvqcTestBridge {}

    function makeControl(): MpvqcMessageBoxLoader {
        const control = createTemporaryObject(objectUnderTest, testCase);
        verify(control);
        return control;
    }

    function waitUntilOpened(control: Item): void {
        tryVerify(() => control.item);
        waitForRendering(control.item?.contentItem);
        tryVerify(() => control.item.opened);
    }

    function test_openMessageBox_data(): var {
        return [
            {
                tag: "backup-error",
                open: control => control.openBackupErrorMessageBox("reason"),
                objectName: "backupErrorMessageBox"
            },
            {
                tag: "custom-export",
                open: control => control.openMessageBox(MpvqcMessageBoxKind.MessageBoxKind.CUSTOM_EXPORT),
                objectName: "customExportMessageBox"
            },
            {
                tag: "export-error",
                open: control => control.openExportErrorMessageBox("reason"),
                objectName: "exportErrorMessageBox"
            },
            {
                tag: "export-template-error",
                open: control => control.openExportTemplateErrorMessageBox("message", 1),
                objectName: "exportTemplateErrorMessageBox"
            },
            {
                tag: "quit",
                open: control => control.openMessageBox(MpvqcMessageBoxKind.MessageBoxKind.QUIT),
                objectName: "quitMessageBox"
            },
            {
                tag: "reset",
                open: control => control.openMessageBox(MpvqcMessageBoxKind.MessageBoxKind.RESET),
                objectName: "resetMessageBox"
            },
            {
                tag: "save-error",
                open: control => control.openSaveErrorMessageBox("reason"),
                objectName: "saveErrorMessageBox"
            },
            {
                tag: "version-check",
                open: control => control.openMessageBox(MpvqcMessageBoxKind.MessageBoxKind.VERSION_CHECK),
                objectName: "versionCheckMessageBox"
            }
        ];
    }

    function test_openMessageBox(data): void {
        const control = makeControl();

        data.open(control);

        waitUntilOpened(control);
        compare(control.item.objectName, data.objectName);
        testCase.bridge.waitForBackgroundJobs();
    }

    function test_errorMessageBoxNamesTheReason_data(): var {
        return [
            {
                tag: "backup-error",
                open: control => control.openBackupErrorMessageBox("reason"),
                title: "Backup Error"
            },
            {
                tag: "export-error",
                open: control => control.openExportErrorMessageBox("reason"),
                title: "Export Error"
            },
            {
                tag: "save-error",
                open: control => control.openSaveErrorMessageBox("reason"),
                title: "Save Error"
            }
        ];
    }

    function test_errorMessageBoxNamesTheReason(data): void {
        const control = makeControl();

        data.open(control);

        waitUntilOpened(control);
        const messageBox = control.item as MpvqcMessageBox;
        compare(messageBox.title, data.title);
        verify(messageBox.text.endsWith("\n\nreason"), "the message box must name the reason");
        testCase.bridge.waitForBackgroundJobs();
    }

    Component {
        id: objectUnderTest

        MpvqcMessageBoxLoader {}
    }
}
