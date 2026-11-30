// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls
import QtTest

import io.github.mpvqc.mpvQC.Python

TestCase {
    id: testCase

    name: "MpvqcTableView::TypeColumn"
    width: 600
    height: 400
    visible: true
    when: windowShown

    readonly property alias _expect: _helpers.expect
    readonly property alias _wait: _helpers.wait

    readonly property int timeout: 2000

    property var control: null

    function init(): void {
        control = _helpers.makeRealCommentTypesControl();
        _settings.setUseCommentTypes(false);
    }

    function cleanup(): void {
        control.destroy();
        control = null;
        _settings.setUseCommentTypes(true);
    }

    function showComments(commentTypes: var): void {
        _helpers.bridge.resetComments();
        _helpers.bridge.importComments(commentTypes.map((commentType, index) => ({
                    "time": (index + 1) * 1000,
                    "commentType": commentType,
                    "comment": `Comment ${index + 1}`
                })));
        _expect.hasEventuallyCount(control, commentTypes.length);
        tryVerify(() => control.commentList.itemAtIndex(commentTypes.length - 1), timeout, "every row should be built");
    }

    function rowPart(row: int, name: string): Item {
        const part = findChild(control.commentList.itemAtIndex(row), name);
        verify(part, `${name} not found in row ${row}`);
        return part;
    }

    function askToDelete(row: int): Label {
        control.commentList.currentIndex = row;
        control.forceActiveFocus();
        keyPress(Qt.Key_Delete);
        _wait.messageBoxOpened(control);
        const metadata = findChild(control, "deleteMetadata") as Label;
        verify(metadata, "deleteMetadata not found");
        return metadata;
    }

    function test_settingMovesTheColumn(): void {
        showComments(["Note"]);
        const typeLabel = rowPart(0, "commentTypeLabel");
        tryCompare(typeLabel, "visible", false);

        _settings.setUseCommentTypes(true);

        tryCompare(typeLabel, "visible", true);

        _settings.setUseCommentTypes(false);

        tryCompare(typeLabel, "visible", false);
    }

    function test_undoAndRedoMoveTheColumnWithTheComments(): void {
        showComments(["Note", "Spelling"]);
        tryCompare(rowPart(0, "commentTypeLabel"), "visible", true);

        control.viewModel.removeRow(1);

        _expect.hasEventuallyCount(control, 1);
        tryCompare(rowPart(0, "commentTypeLabel"), "visible", false);

        control.viewModel.undo();

        _expect.hasEventuallyCount(control, 2);
        tryCompare(rowPart(0, "commentTypeLabel"), "visible", true);

        control.viewModel.redo();

        _expect.hasEventuallyCount(control, 1);
        tryCompare(rowPart(0, "commentTypeLabel"), "visible", false);
    }

    function test_hiddenColumnLeavesNoTypeToDoubleClick(): void {
        showComments(["Note"]);
        const timeLabel = rowPart(0, "timeLabel");
        const commentLabel = rowPart(0, "commentLabel");
        // The row repositions its labels on the next polish
        tryVerify(() => _helpers.bridge.nearlyEqual(commentLabel.x, timeLabel.x + timeLabel.width), timeout, "the comment should start where the type did");

        mouseDoubleClickSequence(commentLabel, 5, commentLabel.height / 2);

        _expect.isEditorShowingCommentPopup(control);
        verify(!findChild(control, "editCommentTypeMenu"));
    }

    function test_deleteConfirmationNamesTheTypeOnlyWhileColumnShown_data(): list<var> {
        return [
            {
                tag: "column-shown",
                commentTypes: ["Note", "Spelling"],
                namesType: true
            },
            {
                tag: "column-hidden",
                commentTypes: ["Note"],
                namesType: false
            },
        ];
    }

    function test_deleteConfirmationNamesTheTypeOnlyWhileColumnShown(data): void {
        showComments(data.commentTypes);

        const metadata = askToDelete(0);

        verify(metadata.text.length > 0, "the time should always be named");
        compare(metadata.text.endsWith("•  Note"), data.namesType, `'${metadata.text}' should ${data.namesType ? "name the type" : "hold the time alone"}`);
        compare(metadata.text.includes("•"), data.namesType);
    }

    function test_deleteConfirmationKeepsTheTypeWhileClosing(): void {
        showComments(["Spelling"]);
        const metadata = askToDelete(0);
        const shownText = metadata.text;
        verify(shownText.endsWith("•  Spelling"), `'${shownText}' should name the type`);

        control.viewModel.removeRow(0);

        _expect.hasEventuallyCount(control, 0);
        compare(metadata.text, shownText);
    }

    TestHelpers {
        id: _helpers

        suite: testCase
    }

    MpvqcTestSettings {
        id: _settings
    }
}
