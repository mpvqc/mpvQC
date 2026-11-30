// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import QtTest

TestCase {
    id: testCase

    name: "MpvqcCommentTypesDialogLayout"
    width: 600
    height: 900
    visible: true
    when: windowShown

    readonly property TestHelpers helper: TestHelpers {
        suite: testCase
    }

    function init(): void {
        failOnWarning(/.*(TypeError|Unable to assign|Binding loop).*/);
        helper.bridge.resetState();
    }

    function cleanup(): void {
        testCase.Window.window.height = 900;
    }

    function test_draftFieldTextStartsAtTheLeadingEdge_data(): var {
        return [
            {
                tag: "latin-draft",
                draft: "ZZZ Draft"
            },
            {
                tag: "hebrew-draft",
                draft: "טיוטה"
            }
        ];
    }

    function test_draftFieldTextStartsAtTheLeadingEdge(data): void {
        const dialog = helper.makeDialog();
        const field = helper.textField(dialog);
        field.text = data.draft;
        for (const mirrored of [false, true, false]) {
            dialog.contentItem.LayoutMirroring.enabled = mirrored;
            verify(waitForPolish(dialog.contentItem.Window.window), "dialog layout should settle after mirroring");
            tryCompare(field, "effectiveHorizontalAlignment", mirrored ? Text.AlignRight : Text.AlignLeft);
            tryVerify(() => {
                const start = field.positionToRectangle(0).x;
                const end = field.positionToRectangle(field.length).x;
                const edge = mirrored ? Math.max(start, end) : Math.min(start, end);
                // positionToRectangle() reports text-layout coordinates, without padding.
                const expected = mirrored ? field.width - field.leftPadding - field.rightPadding : 0;
                return helper.bridge.nearlyEqual(edge, expected);
            }, 1000, "draft text should render at the leading edge");
        }
    }

    function test_useSwitchSitsAtTheTrailingEdgeFoldedOrNot_data(): var {
        return helper.mirroringData();
    }

    function test_useSwitchSitsAtTheTrailingEdgeFoldedOrNot(data): void {
        const dialog = helper.makeDialog(data.mirrored);
        const card = helper.find(dialog.contentItem, "commentTypesUseCard");
        const toggle = helper.useTypesSwitch(dialog);
        const title = helper.find(card, "cardTitle");
        const padding = 20;

        for (let toggles = 0; toggles < 2; toggles++) {
            const switchLeft = toggle.mapToItem(card, 0, 0).x;
            const titleLeft = title.mapToItem(card, 0, 0).x;
            const trailingMargin = data.mirrored ? switchLeft : card.width - switchLeft - toggle.width;
            const leadingMargin = data.mirrored ? card.width - titleLeft - title.width : titleLeft;
            verify(helper.bridge.nearlyEqual(trailingMargin, padding), `the switch should sit ${padding} from the trailing edge, not ${trailingMargin}`);
            verify(helper.bridge.nearlyEqual(leadingMargin, padding), `the label should sit ${padding} from the leading edge, not ${leadingMargin}`);
            verify(helper.bridge.verticallyInside(card, dialog.contentItem));
            helper.toggleUseTypes(dialog);
        }
    }

    function test_eightCompleteRowsFitTheDefaultWindow_data(): var {
        return [
            {
                tag: "no-feedback",
                draft: ""
            },
            {
                tag: "bracket-feedback",
                draft: "ZZZ [Bracketed]"
            }
        ];
    }

    function test_eightCompleteRowsFitTheDefaultWindow(data): void {
        testCase.Window.window.height = 720;
        const dialog = helper.makeDialog();
        helper.addTypes(dialog, 5);
        const list = helper.listView(dialog);
        list.positionViewAtBeginning();
        const listTop = () => list.mapToItem(dialog.contentItem, 0, 0).y;
        const listTopWithoutFeedback = listTop();
        const heightWithoutFeedback = dialog.height;

        helper.textField(dialog).text = data.draft;
        verify(waitForPolish(dialog.contentItem.Window.window));

        compare(helper.validationLabel(dialog).text !== "", data.draft !== "");
        verify(helper.bridge.nearlyEqual(listTop(), listTopWithoutFeedback), `feedback must not move the list from ${listTopWithoutFeedback} to ${listTop()}`);
        verify(helper.bridge.nearlyEqual(dialog.height, heightWithoutFeedback), `feedback must not resize the dialog from ${heightWithoutFeedback} to ${dialog.height}`);
        verify(helper.bridge.verticallyInside(helper.typesCard(dialog), dialog.contentItem), "the types card must stay above the buttons");
        for (let i = 0; i < 8; i++) {
            verify(helper.bridge.verticallyInside(helper.rowPart(list, i, "commentTypeDelegate"), list), `row ${i} must be completely visible`);
        }
    }
}
