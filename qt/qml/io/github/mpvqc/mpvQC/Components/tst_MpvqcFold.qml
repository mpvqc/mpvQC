// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtTest

import io.github.mpvqc.mpvQC.Python

TestCase {
    id: testCase

    name: "MpvqcFold"
    width: 400
    height: 400
    visible: true
    when: windowShown

    readonly property MpvqcTestBridge bridge: MpvqcTestBridge {}
    readonly property int contentHeight: 100

    function makeControl(properties = {}): Item {
        const column = createTemporaryObject(objectUnderTest, testCase, properties);
        verify(column);
        verify(waitForRendering(column));
        return column;
    }

    function waitForHeight(column: Item, expected: real): void {
        tryVerify(() => bridge.nearlyEqual(column.fold.height, expected), 5000, `the fold should settle at ${expected}, not ${column.fold.height}`);
        verify(bridge.nearlyEqual(column.below.y, expected), `what follows the fold should sit at ${expected}, not ${column.below.y}`);
    }

    function test_startsAtItsRestingHeightWithoutMotion_data(): var {
        return [
            {
                tag: "expanded",
                expanded: true,
                height: testCase.contentHeight
            },
            {
                tag: "folded",
                expanded: false,
                height: 0
            }
        ];
    }

    function test_startsAtItsRestingHeightWithoutMotion(data): void {
        const column = makeControl({
            expanded: data.expanded
        });

        compare(column.fold.height, data.height);
        compare(column.content.visible, data.expanded);
        compare(column.below.y, data.height);
    }

    function test_foldsAndUnfoldsWithMotion(): void {
        const column = makeControl();
        const fold = column.fold;

        column.expanded = false;

        verify(fold.implicitHeight > 0, "folding should take time");
        verify(!fold.enabled, "a folding section must not take input");
        waitForHeight(column, 0);
        tryCompare(column.content, "visible", false);

        column.expanded = true;

        verify(fold.implicitHeight < testCase.contentHeight, "unfolding should take time");
        verify(column.content.visible);
        waitForHeight(column, testCase.contentHeight);
        verify(fold.enabled);
        tryCompare(fold, "opacity", 1);
    }

    function test_changesOutOfViewApplyWithoutMotion(): void {
        const column = makeControl();
        column.visible = false;

        column.expanded = false;

        compare(column.fold.implicitHeight, 0);
        compare(column.fold.opacity, 0);
    }

    function test_foldedContentIsSkippedByKeyboardFocus(): void {
        const column = createTemporaryObject(focusChain, testCase);
        verify(column);
        verify(waitForRendering(column));
        column.before.forceActiveFocus();
        keyClick(Qt.Key_Tab);
        verify(column.inside.activeFocus, "tab should reach unfolded content");

        column.expanded = false;

        verify(!column.inside.activeFocus, "folding must take focus off its content");
        column.before.forceActiveFocus();
        keyClick(Qt.Key_Tab);
        verify(column.after.activeFocus, "tab must skip the folded content");
    }

    Component {
        id: objectUnderTest

        ColumnLayout {
            property bool expanded: true

            readonly property alias fold: _fold
            readonly property alias content: _content
            readonly property alias below: _below

            width: testCase.width
            spacing: 0

            MpvqcFold {
                id: _fold

                expanded: parent.expanded

                Layout.fillWidth: true

                Rectangle {
                    id: _content

                    implicitHeight: testCase.contentHeight

                    Layout.fillWidth: true
                }
            }

            Item {
                id: _below

                implicitHeight: 10

                Layout.fillWidth: true
            }
        }
    }

    Component {
        id: focusChain

        ColumnLayout {
            property bool expanded: true

            readonly property alias before: _before
            readonly property alias inside: _inside
            readonly property alias after: _after

            width: testCase.width

            Button {
                id: _before
            }

            MpvqcFold {
                expanded: parent.expanded

                Layout.fillWidth: true

                Button {
                    id: _inside
                }
            }

            Button {
                id: _after
            }
        }
    }
}
