// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtTest

TestCase {
    id: testCase

    width: 400
    height: 400
    visible: true
    when: windowShown
    name: "MpvqcNewCommentMenu"

    function makeControl(properties = {}): var {
        const control = createTemporaryObject(objectUnderTest, testCase, properties);
        verify(control);
        return control;
    }

    function makeSpy(control, signalName): var {
        const spy = createTemporaryObject(signalSpy, testCase, {
            target: control,
            signalName: signalName
        });
        verify(spy);
        return spy;
    }

    function highlightedIndices(control): var {
        const indices = [];
        for (let i = 0; i < control.count; i++) {
            if (control.itemAt(i).highlighted) {
                indices.push(i);
            }
        }
        return indices;
    }

    function test_keyRequest_highlightsFirstType() {
        const control = makeControl();

        control.requestByKey();

        tryCompare(control, "opened", true);
        compare(highlightedIndices(control), [0]);
    }

    function test_pointerRequest_highlightsNothing_data() {
        return [
            {
                tag: "first request",
                prepare: control => {}
            },
            {
                tag: "after a key request",
                prepare: control => {
                    control.requestByKey();
                    tryCompare(control, "opened", true);
                    keyClick(Qt.Key_Escape);
                    tryCompare(control, "visible", false);
                }
            },
        ];
    }

    function test_pointerRequest_highlightsNothing(data) {
        const control = makeControl();
        data.prepare(control);

        control.requestByPointer();

        tryCompare(control, "opened", true);
        compare(highlightedIndices(control), []);
    }

    function test_keyRequest_returnChoosesHighlightedType_data() {
        return [
            {
                tag: "first type",
                downPresses: 0,
                expected: "1"
            },
            {
                tag: "second type",
                downPresses: 1,
                expected: "ABC"
            },
        ];
    }

    function test_keyRequest_returnChoosesHighlightedType(data) {
        const control = makeControl();
        const spy = makeSpy(control, "commentTypeChosen");
        control.requestByKey();

        for (let i = 0; i < data.downPresses; i++) {
            keyClick(Qt.Key_Down);
        }
        keyClick(Qt.Key_Return);

        compare(spy.count, 1);
        compare(spy.invocation(0).arg(0), data.expected);
        compare(control.pausePlayerCount, 1);
    }

    function test_cancel() {
        const control = makeControl();
        const spy = makeSpy(control, "commentTypeChosen");

        control.requestByKey();

        keyClick(Qt.Key_Escape);
        compare(spy.count, 0);
        compare(control.pausePlayerCount, 1);
    }

    function test_usingCommentTypes_requestOpensMenuWithConfiguredTypes_data() {
        return [
            {
                tag: "key",
                request: control => control.requestByKey()
            },
            {
                tag: "pointer",
                request: control => control.requestByPointer()
            },
        ];
    }

    function test_usingCommentTypes_requestOpensMenuWithConfiguredTypes(data) {
        const control = makeControl();

        data.request(control);

        tryCompare(control, "opened", true);
        compare(control.count, 4);
        compare(control.itemAt(1).literalText, "ABC");
        compare(control.pausePlayerCount, 1);
    }

    function test_usingCommentTypes_singleConfiguredTypeStillOpensMenu() {
        const control = makeControl({
            commentTypes: ["Only"]
        });
        const withoutTypeSpy = makeSpy(control, "commentWithoutTypeRequested");

        control.requestByKey();

        tryCompare(control, "opened", true);
        compare(control.count, 1);
        compare(control.itemAt(0).literalText, "Only");
        compare(withoutTypeSpy.count, 0);
    }

    function test_withoutCommentTypes_keyRequestsCommentAndOpensNoMenu() {
        const control = makeControl({
            useCommentTypes: false
        });
        const typedSpy = makeSpy(control, "commentTypeChosen");
        const withoutTypeSpy = makeSpy(control, "commentWithoutTypeRequested");

        control.requestByKey();

        compare(withoutTypeSpy.count, 1);
        compare(typedSpy.count, 0);
        verify(!control.visible);
    }

    function test_withoutCommentTypes_pointerOpensMenuWithOnlyAddComment() {
        const control = makeControl({
            useCommentTypes: false
        });
        const typedSpy = makeSpy(control, "commentTypeChosen");
        const withoutTypeSpy = makeSpy(control, "commentWithoutTypeRequested");

        control.requestByPointer();

        tryCompare(control, "opened", true);
        compare(control.count, 1);
        compare(control.itemAt(0).text, "Add Comment");
        compare(control.pausePlayerCount, 1);
        compare(withoutTypeSpy.count, 0);

        mouseClick(control.itemAt(0));

        tryCompare(withoutTypeSpy, "count", 1);
        compare(typedSpy.count, 0);
    }

    function test_withoutCommentTypes_escapeOnAddCommentMenuRequestsNothing() {
        const control = makeControl({
            useCommentTypes: false
        });
        const typedSpy = makeSpy(control, "commentTypeChosen");
        const withoutTypeSpy = makeSpy(control, "commentWithoutTypeRequested");

        control.requestByPointer();
        tryCompare(control, "opened", true);
        keyClick(Qt.Key_Escape);

        tryCompare(control, "visible", false);
        compare(withoutTypeSpy.count, 0);
        compare(typedSpy.count, 0);
    }

    function test_turningCommentTypesOff_replacesTypesWithAddComment() {
        const control = makeControl();
        compare(control.count, 4);

        control.useCommentTypes = false;

        tryCompare(control, "count", 1);
        compare(control.itemAt(0).text, "Add Comment");

        control.useCommentTypes = true;

        tryCompare(control, "count", 4);
    }

    function test_hidden_after_close() {
        const control = makeControl();

        control.requestByKey();
        tryCompare(control, "visible", true);

        control.close();
        tryCompare(control, "visible", false);
    }

    Component {
        id: signalSpy

        SignalSpy {
            function invocation(invocation: int): var {
                const inv = signalArguments[invocation];
                return {
                    arg: index => inv[index]
                };
            }
        }
    }

    Component {
        id: objectUnderTest

        MpvqcNewCommentMenu {
            id: menu

            property var commentTypes: ["1", "ABC", "3", "4"]
            property bool useCommentTypes: true
            property int pausePlayerCount: 0

            viewModel: QtObject {
                readonly property var commentTypes: menu.commentTypes
                readonly property bool useCommentTypes: menu.useCommentTypes
                function cursorPosition(): point {
                    return Qt.point(0, 0);
                }
                function pausePlayer(): void {
                    menu.pausePlayerCount += 1;
                }
            }
        }
    }
}
