// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import QtTest

TestCase {
    id: testCase

    width: 600
    height: 400
    visible: true
    when: windowShown
    name: "MpvqcTableView::EditingComment"

    readonly property alias _clickHelper: _helpers.clickHelper
    readonly property alias _expect: _helpers.expect
    readonly property alias _find: _helpers.find
    readonly property alias _wait: _helpers.wait

    readonly property int timeout: 2000

    property var control: null

    function init(): void {
        control = _helpers.makeControl();
        control.commentList.currentIndex = 2;
        waitForRendering(control);
        const pt = _clickHelper.centerOfCommentLabel(control, 2);
        testCase.mouseDoubleClickSequence(control, pt.x, pt.y);
        _wait.editControlOpened(control);
        _expect.isEditing(control);
        _expect.isNotInteractive(control);
        _expect.isEditorShowingCommentPopup(control);
        _expect.hasCurrentIndex(control, 2);
    }

    function cleanup(): void {
        control.destroy();
        control = null;
    }

    function test_editorOpensWithCurrentCommentSelectedAndReady(): void {
        const textField = _find.commentTextArea(control);
        compare(textField.text, "Comment 3");
        compare(textField.selectedText, "Comment 3");
    }

    function test_singleClick_data(): list<var> {
        return [
            {
                tag: "selected-row-play-button",
                clickPoint: c => _clickHelper.topRightOfPlayButton(c, 2),
                expectedIndex: 2
            },
            {
                tag: "selected-row-time-label",
                clickPoint: c => _clickHelper.topLeftOfTimeLabel(c, 2),
                expectedIndex: 2
            },
            {
                tag: "selected-row-comment-type-label",
                clickPoint: c => _clickHelper.topRightOfCommentTypeLabel(c, 2),
                expectedIndex: 2
            },
            {
                tag: "other-row-play-button",
                clickPoint: c => _clickHelper.topRightOfPlayButton(c, 1),
                expectedIndex: 1
            },
            {
                tag: "other-row-time-label",
                clickPoint: c => _clickHelper.topLeftOfTimeLabel(c, 1),
                expectedIndex: 1
            },
            {
                tag: "other-row-comment-type-label",
                clickPoint: c => _clickHelper.topRightOfCommentTypeLabel(c, 1),
                expectedIndex: 1
            },
            {
                tag: "other-row-comment-label",
                clickPoint: c => _clickHelper.topRightOfCommentLabel(c, 1),
                expectedIndex: 1
            },
        ];
    }

    function test_singleClick(data): void {
        const editedValue = "edited";
        _helpers.typeWord(editedValue);
        const pt = data.clickPoint(control);
        testCase.mouseClick(control, pt.x, pt.y);
        _wait.editControlClosed(control);
        _expect.hasItemComment(control, 2, editedValue);
        _expect.hasCurrentIndex(control, data.expectedIndex);
        _expect.isNotEditing(control);
    }

    function test_doubleClick_data(): list<var> {
        return [
            {
                tag: "selected-row-play-button",
                clickPoint: c => _clickHelper.topRightOfPlayButton(c, 2),
                expectedIndex: 2,
                expectedEditor: ""
            },
            {
                tag: "selected-row-time-label",
                clickPoint: c => _clickHelper.topLeftOfTimeLabel(c, 2),
                expectedIndex: 2,
                expectedEditor: "timePopup"
            },
            {
                tag: "selected-row-comment-type-label",
                clickPoint: c => _clickHelper.topRightOfCommentTypeLabel(c, 2),
                expectedIndex: 2,
                expectedEditor: "commentTypeMenu"
            },
            {
                tag: "other-row-play-button",
                clickPoint: c => _clickHelper.topRightOfPlayButton(c, 1),
                expectedIndex: 1,
                expectedEditor: ""
            },
            // "other-row-time-label" flakes roughly 1 in 10 full-suite runs
            // (commentPopup → timePopup transition on a real compositor).
            {
                tag: "other-row-time-label",
                clickPoint: c => _clickHelper.topLeftOfTimeLabel(c, 1),
                expectedIndex: 1,
                expectedEditor: "timePopup"
            },
            {
                tag: "other-row-comment-type-label",
                clickPoint: c => _clickHelper.topRightOfCommentTypeLabel(c, 1),
                expectedIndex: 1,
                expectedEditor: "commentTypeMenu"
            },
        ];
    }

    function test_doubleClick(data): void {
        const editedValue = "edited";
        _helpers.typeWord(editedValue);
        const pt = data.clickPoint(control);
        testCase.mouseDoubleClickSequence(control, pt.x, pt.y);
        waitForRendering(control);
        _expect.hasItemComment(control, 2, editedValue);
        _expect.hasCurrentIndex(control, data.expectedIndex);
        if (data.expectedEditor) {
            _expect.isEditorShowing(control, data.expectedEditor);
            _expect.isEditing(control);
        } else {
            _expect.isNotEditing(control);
        }
    }

    // Ticket #248: Comment line text disappears when switching lines via double-click while editing
    function test_doubleClickOtherRowCommentLabel(): void {
        const editedValue = "edited";
        _helpers.typeWord(editedValue);

        const ptRow1 = _clickHelper.topRightOfCommentLabel(control, 1);
        testCase.mouseDoubleClickSequence(control, ptRow1.x, ptRow1.y);
        _wait.editControlOpened(control);

        compare(control.getItem(2, "comment"), editedValue);
        waitForRendering(control);

        _expect.isEditing(control);
        _expect.hasCurrentIndex(control, 1);
        compare(_find.commentTextArea(control).text, "Comment 2");
        compare(control.commentList.itemAtIndex(1).commentLabel.text, "");

        const ptRow0 = _clickHelper.topRightOfCommentLabel(control, 0);
        testCase.mouseClick(control, ptRow0.x, ptRow0.y);

        tryCompare(control.commentList.itemAtIndex(1).commentLabel, "text", "Comment 2");
    }

    function test_rightClick_data(): list<var> {
        return [
            {
                tag: "selected-row",
                clickPoint: c => _clickHelper.topRightOfCommentTypeLabel(c, 2)
            },
            {
                tag: "other-row",
                clickPoint: c => _clickHelper.topRightOfCommentLabel(c, 1)
            },
            {
                tag: "below-the-rows",
                clickPoint: c => Qt.point(c.width / 2, c.height - 20)
            },
        ];
    }

    function test_rightClick(data): void {
        const editedValue = "edited";
        _helpers.typeWord(editedValue);
        const pt = data.clickPoint(control);
        testCase.mouseClick(control, pt.x, pt.y, Qt.RightButton);
        _wait.editControlClosed(control);
        waitForRendering(control);
        _expect.hasItemComment(control, 2, editedValue);
        _expect.hasCurrentIndex(control, 2);
        _expect.hasContextMenuClosed(control);
        _expect.isNotEditing(control);
    }

    function test_rightClickInsideEditorKeepsEditing(): void {
        const textArea = _find.commentTextArea(control);
        testCase.mouseClick(textArea, textArea.width / 2, textArea.height / 2, Qt.RightButton);
        _expect.isEditing(control);
        _expect.isEditorShowingCommentPopup(control);
    }

    function test_keyEventsAreNotHandled(): void {
        _expect.isNotInteractive(control);
    }

    function test_playButtonDoesNotJumpToTime(): void {
        const timeBefore = control.viewModel.lastJumpToTime;
        const pt = _clickHelper.centerOfPlayButton(control, 2);
        testCase.mouseClick(control, pt.x, pt.y);
        _expect.hasLastJumpedToTime(control, timeBefore);
    }

    function test_arrowKeysDoNotChangeRow_data(): list<var> {
        return [
            {
                tag: "up",
                key: Qt.Key_Up
            },
            {
                tag: "down",
                key: Qt.Key_Down
            },
        ];
    }

    function test_arrowKeysDoNotChangeRow(data): void {
        _expect.hasCurrentIndex(control, 2);
        keyPress(data.key);
        _expect.hasCurrentIndex(control, 2);
        _expect.isEditing(control);
    }

    function test_selectOtherRowCommitsEdit(): void {
        const editedValue = "edited";
        _helpers.typeWord(editedValue);
        const pt = _clickHelper.topRightOfCommentLabel(control, 1);
        testCase.mouseClick(control, pt.x, pt.y);
        _wait.editControlClosed(control);
        _expect.hasItemComment(control, 2, editedValue);
        _expect.hasCurrentIndex(control, 1);
        _expect.isNotEditing(control);
    }

    function test_returnCommitsComment(): void {
        const editedValue = "edited";
        _helpers.typeWord(editedValue);
        keyPress(Qt.Key_Return);
        _wait.editControlClosed(control);
        _expect.hasItemComment(control, 2, editedValue);
        _expect.hasCurrentIndex(control, 2);
        _expect.isNotEditing(control);
    }

    function test_returnCommitsNormalizedComment(): void {
        _find.commentTextArea(control).text = "  soft\u00adhyphen\nline ";
        keyPress(Qt.Key_Return);
        _wait.editControlClosed(control);
        _expect.hasItemComment(control, 2, "softhyphenline");
    }

    function test_returnCommitsCommentUnchanged(): void {
        const currentValue = control.getItem(2, "comment");
        keyPress(Qt.Key_Return);
        _wait.editControlClosed(control);
        _expect.hasItemComment(control, 2, currentValue);
        _expect.hasCurrentIndex(control, 2);
        _expect.isNotEditing(control);
    }

    function test_escapeAbortsEdit(): void {
        const currentValue = control.getItem(2, "comment");
        _helpers.typeWord("edited");
        keyPress(Qt.Key_Escape);
        _wait.editControlClosed(control);
        _expect.hasItemComment(control, 2, currentValue);
        _expect.hasCurrentIndex(control, 2);
        _expect.isNotEditing(control);
    }

    function test_focusLossCommitsEdit(): void {
        const editedValue = "edited";
        _helpers.typeWord(editedValue);
        control.forceActiveFocus(); // ideally simulate click outside the window
        _wait.editControlClosed(control);
        _expect.hasItemComment(control, 2, editedValue);
        _expect.hasCurrentIndex(control, 2);
        _expect.isNotEditing(control);
    }

    function test_importCommitsEdit(): void {
        const editedValue = "edited";
        _helpers.typeWord(editedValue);

        _helpers.bridge.importComments([
            {
                "time": 99 * 1000,
                "commentType": "Comment Type 1",
                "comment": "Imported"
            },
        ]);

        _wait.editControlClosed(control);
        _expect.isNotEditing(control);
        _expect.hasItemComment(control, 2, editedValue);
        _expect.hasActiveFocus(control);
    }

    function test_editorCanBeReopened(): void {
        keyPress(Qt.Key_Escape);
        _wait.editControlClosed(control);
        _expect.isNotEditing(control);

        keyPress(Qt.Key_Return);
        _wait.editControlOpened(control);
        _expect.isEditing(control);
    }

    TestHelpers {
        id: _helpers

        suite: testCase
    }
}
