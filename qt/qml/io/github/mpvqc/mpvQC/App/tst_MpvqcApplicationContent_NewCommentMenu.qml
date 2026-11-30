// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import QtTest

TestCase {
    id: testCase

    name: "MpvqcApplicationContent::NewCommentMenu"
    width: 1280
    height: 720
    visible: true
    when: windowShown

    function init(): void {
        it.resetState();
    }

    function test_mouseClick_addsCommentOfChosenType_data() {
        return [
            {
                tag: "keyboard"
            },
            {
                tag: "rightClick"
            },
        ];
    }

    function test_mouseClick_addsCommentOfChosenType(data): void {
        const control = it.makeControl();
        const commentTypes = it.settings.commentTypes();

        const menu = data.tag === "rightClick" ? it.menu.openNewCommentMenuViaRightClick(control) : it.menu.openNewCommentMenu(control);
        const firstItem = menu.itemAt(0);
        verify(firstItem, "expected at least one menu item");
        mouseClick(firstItem);

        it.expect.commentCount(control, 1);
        it.expect.commentTypeAt(control, 0, commentTypes[0]);
        it.expect.commentEditorHasFocus(control);
    }

    function test_keyboardNavigation_addsCommentOfHighlightedType_data() {
        return [
            {
                tag: "first type",
                downPresses: 0
            },
            {
                tag: "second type",
                downPresses: 1
            },
        ];
    }

    function test_keyboardNavigation_addsCommentOfHighlightedType(data): void {
        const control = it.makeControl();
        const commentTypes = it.settings.commentTypes();

        it.menu.openNewCommentMenu(control);
        for (let i = 0; i < data.downPresses; i++) {
            keyClick(Qt.Key_Down);
        }
        keyClick(Qt.Key_Return);

        it.expect.commentCount(control, 1);
        it.expect.commentTypeAt(control, 0, commentTypes[data.downPresses]);
        it.expect.commentEditorHasFocus(control);
    }

    function test_rightClick_highlightsNoType(): void {
        const control = it.makeControl();

        const menu = it.menu.openNewCommentMenuViaRightClick(control);

        for (let i = 0; i < menu.count; i++) {
            verify(!menu.itemAt(i).highlighted, `item ${i} is highlighted`);
        }
    }

    function test_chosenCommentType_emitsDisableFullScreenRequested(): void {
        const control = it.makeControl();
        const spy = it.makeSpy(control, "disableFullScreenRequested");

        const menu = it.menu.openNewCommentMenu(control);
        const firstItem = menu.itemAt(0);
        verify(firstItem, "expected at least one menu item");
        mouseClick(firstItem);

        tryVerify(() => spy.count === 1);
    }

    function test_escape_closesMenuWithoutAddingComment(): void {
        const control = it.makeControl();

        const menu = it.menu.openNewCommentMenu(control);
        keyClick(Qt.Key_Escape);

        tryVerify(() => !menu.opened);
        it.expect.commentCount(control, 0);
        it.expect.commentListHasFocus(control);
    }

    function test_withoutCommentTypes_keyAddsNoteWithoutMenu(): void {
        const control = it.makeControl();
        it.settings.setUseCommentTypes(false);
        it.bridge.loadVideo({
            "duration": 10,
            "timePos": 2.5
        });

        it.find.tableView(control).forceActiveFocus();
        keyClick(Qt.Key_E);

        it.expect.commentCount(control, 1);
        it.expect.commentEditorHasFocus(control);
        it.expect.commentTypeAt(control, 0, "Note");
        it.expect.commentTimeAt(control, 0, 2500);
        verify(!it.find.newCommentMenu(control).visible);
    }

    function test_withoutCommentTypes_keyEmitsDisableFullScreenRequested(): void {
        const control = it.makeControl();
        it.settings.setUseCommentTypes(false);
        const spy = it.makeSpy(control, "disableFullScreenRequested");

        it.find.tableView(control).forceActiveFocus();
        keyClick(Qt.Key_E);

        it.expect.commentCount(control, 1);
        compare(spy.count, 1);
    }

    function test_withoutCommentTypes_rightClickOffersAddComment(): void {
        const control = it.makeControl();
        it.settings.setUseCommentTypes(false);
        const spy = it.makeSpy(control, "disableFullScreenRequested");

        const menu = it.menu.openNewCommentMenuViaRightClick(control);

        compare(menu.count, 1);
        compare(menu.itemAt(0).text, "Add Comment");
        it.expect.commentCount(control, 0);

        mouseClick(menu.itemAt(0));

        it.expect.commentCount(control, 1);
        it.expect.commentEditorHasFocus(control);
        it.expect.commentTypeAt(control, 0, "Note");
        compare(spy.count, 1);
    }

    function test_withoutCommentTypes_escapeOnAddCommentMenuAddsNothing(): void {
        const control = it.makeControl();
        it.settings.setUseCommentTypes(false);

        const menu = it.menu.openNewCommentMenuViaRightClick(control);
        compare(menu.itemAt(0).text, "Add Comment");
        keyClick(Qt.Key_Escape);

        tryVerify(() => !menu.visible);
        it.expect.commentCount(control, 0);
        verify(!it.find.commentTextArea(control), "no editor should open");
    }

    TestHelpers {
        id: it

        suite: testCase
    }
}
