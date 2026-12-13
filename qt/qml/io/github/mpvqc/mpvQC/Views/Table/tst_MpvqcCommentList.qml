// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import QtTest

import io.github.mpvqc.mpvQC.Python

TestCase {
    id: testCase

    name: "MpvqcCommentList"
    width: 600
    height: 400
    visible: true
    when: windowShown

    readonly property MpvqcTestBridge bridge: MpvqcTestBridge {}

    function makeControl(): var {
        bridge.resetComments();
        bridge.importComments([
            {
                "time": 0,
                "commentType": "Comment Type 1",
                "comment": "first"
            },
            {
                "time": 3,
                "commentType": "Comment Type 2",
                "comment": "second"
            },
            {
                "time": 6,
                "commentType": "Comment Type 3",
                "comment": "third"
            },
        ]);
        const control = createTemporaryObject(objectUnderTest, testCase);
        verify(control);
        waitForRendering(control);
        compare(control.count, 3);
        return control;
    }

    function commentLabelTexts(control: var): list<string> {
        return [0, 1, 2].map(row => findChild(control.itemAtIndex(row), "commentLabel").text);
    }

    function test_rowsAskForMatchPositionsOnlyWhileAQueryIsSet(): void {
        const control = makeControl();
        const asked = control.searchBoxViewModel.askedFor;

        compare(asked.length, 0);
        compare(commentLabelTexts(control), ["first", "second", "third"]);

        control.searchQuery = "a";
        compare(asked.slice().sort(), ["first", "second", "third"]);
        compare(commentLabelTexts(control), ["<b><u>f</u></b>irst", "<b><u>s</u></b>econd", "<b><u>t</u></b>hird"]);

        control.searchQuery = "b";
        compare(asked.length, 6);

        control.searchQuery = "";
        compare(asked.length, 6);
        compare(commentLabelTexts(control), ["first", "second", "third"]);
    }

    Component {
        id: objectUnderTest

        MpvqcCommentList {
            width: testCase.width
            height: testCase.height

            viewModel: MpvqcCommentTableViewModel {}
            rowPopupOpen: false
            searchQuery: ""

            searchBoxViewModel: MpvqcCommentSearchBoxViewModel {
                readonly property var askedFor: []

                function matchPositions(text: string): var {
                    askedFor.push(text);
                    return [0, 1];
                }
            }
        }
    }
}
