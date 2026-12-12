// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls
import QtTest

TestCase {
    id: testCase

    name: "MpvqcApplicationContent::BackupFailure"
    width: 1280
    height: 720
    visible: true
    when: windowShown

    function init(): void {
        it.resetState();
    }

    function test_backupIntoAMissingFolder_opensBackupErrorMessageBox(): void {
        const control = it.makeControl();
        it.bridge.removeBackupFolder();

        it.comment.add(control, "Translation", "hello");

        const messageBox = it.find.openedDialog(control, "backupErrorMessageBox");
        compare(messageBox.title, "Backup Error");
        verify(!messageBox.text.endsWith("\n\n"), "the message box must name the reason");
    }

    function test_opensBackupErrorMessageBoxWithTheReason(): void {
        const control = it.makeControl();

        it.bridge.failBackup("disk full");

        const messageBox = it.find.openedDialog(control, "backupErrorMessageBox");
        verify(messageBox.text.endsWith("disk full"), "the message box must name the reason");
    }

    function test_opensItsMessageBoxAgainOnTheNextFailure(): void {
        const control = it.makeControl();
        it.bridge.failBackup("disk full");
        const first = it.find.openedDialog(control, "backupErrorMessageBox");
        mouseClick(first.standardButton(Dialog.Ok));
        tryVerify(() => !findChild(control, "backupErrorMessageBox"));

        it.bridge.failBackup("still full");

        const second = it.find.openedDialog(control, "backupErrorMessageBox");
        verify(second.text.endsWith("still full"));
    }

    function test_keepsTheMessageBoxThatIsStillLoading(): void {
        const control = it.makeControl();
        it.comment.add(control, "Translation", "");
        tryVerify(() => !it.bridge.saved);
        it.menu.trigger(control, "fileMenu", "newQcDocumentMenuItem");

        it.bridge.failBackup("disk full");

        it.find.openedDialog(control, "resetMessageBox");
    }

    function test_keepsTheOpenMessageBoxAnswerable(): void {
        const control = it.makeControl();
        it.comment.add(control, "Translation", "");
        tryVerify(() => !it.bridge.saved);
        it.menu.trigger(control, "fileMenu", "newQcDocumentMenuItem");
        const messageBox = it.find.openedDialog(control, "resetMessageBox");

        it.bridge.failBackup("disk full");

        const button = messageBox.standardButton(Dialog.Yes);
        verify(button, "the reset confirmation must stay open");
        mouseClick(button);
        it.expect.commentCount(control, 0);
    }

    TestHelpers {
        id: it

        suite: testCase
    }
}
