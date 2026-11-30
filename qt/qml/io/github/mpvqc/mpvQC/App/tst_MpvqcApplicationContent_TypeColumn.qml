// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import QtTest

TestCase {
    id: testCase

    name: "MpvqcApplicationContent::TypeColumn"
    width: 1280
    height: 720
    visible: true
    when: windowShown

    readonly property int timeout: 5000

    function init(): void {
        it.resetState();
    }

    function importComplexDocument(control: Item): void {
        it.menu.trigger(control, "fileMenu", "openQcDocumentsMenuItem");
        const fileDialog = it.find.openedDialog(control, "importDocumentsFileDialog");
        fileDialog.viewModel.openDocuments([it.bridge.importComplexDocument()]);
        fileDialog.close();
        it.bridge.waitForBackgroundJobs();

        const wizard = it.wizard.opened(control);
        for (let step = 1; step < wizard.viewModel.steps.length; step++) {
            it.wizard.advance(wizard);
        }
        it.wizard.clickPrimary(wizard);
        tryVerify(() => !wizard.opened);
        it.bridge.waitForBackgroundJobs();
    }

    function deleteRow(control: Item, row: int): void {
        const tableView = it.find.tableView(control);
        const before = tableView.commentCount;
        tableView.viewModel.askToDeleteRow(row);
        it.find.openedDialog(control, "deleteConfirmationMessageBox").accept();
        it.expect.commentCount(control, before - 1);
        tryVerify(() => !findChild(control, "deleteConfirmationMessageBox"));
    }

    function changeTypeToNote(control: Item, row: int): void {
        const label = it.find.commentTypeLabel(control, row);
        mouseDoubleClickSequence(label, label.width / 2, label.height / 2);
        tryVerify(() => findChild(control, "editCommentTypeMenu")?.opened);
        const menu = findChild(control, "editCommentTypeMenu");
        for (let i = 0; i < menu.count; i++) {
            const item = menu.itemAt(i);
            if (item?.commentType === "Note") {
                mouseClick(item);
                break;
            }
        }
        it.expect.commentTypeAt(control, row, "Note");
        tryVerify(() => !findChild(control, "editCommentTypeMenu"));
    }

    function test_columnHidesReappearsOnImportAndHidesAgain(): void {
        const control = it.makeControl();
        it.settings.setUseCommentTypes(false);
        it.comment.add(control, "Note", "plain");
        it.expect.typeColumnShown(control, false);

        importComplexDocument(control);

        it.expect.commentCount(control, 3);
        it.expect.commentTypeAt(control, 1, "Translation");
        it.expect.commentTypeAt(control, 2, "Spelling");
        it.expect.typeColumnShown(control, true);

        deleteRow(control, 2);

        it.expect.typeColumnShown(control, true);

        changeTypeToNote(control, 1);

        it.expect.typeColumnShown(control, false);
    }

    TestHelpers {
        id: it

        suite: testCase
    }
}
