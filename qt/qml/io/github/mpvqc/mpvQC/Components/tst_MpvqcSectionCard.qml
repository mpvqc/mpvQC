// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtTest

import io.github.mpvqc.mpvQC.Python
import io.github.mpvqc.mpvQC.Utility

TestCase {
    id: testCase

    name: "MpvqcSectionCard"
    width: 400
    height: 400
    visible: true
    when: windowShown

    readonly property MpvqcTestBridge bridge: MpvqcTestBridge {}
    readonly property int expectedPadding: 20

    function makeControl(properties = {}): Item {
        const control = createTemporaryObject(objectUnderTest, testCase, properties);
        verify(control);
        waitForRendering(control);
        return control;
    }

    function makeControlWithTitleAction(properties = {}): Item {
        const control = createTemporaryObject(objectUnderTestWithTitleAction, testCase, properties);
        verify(control);
        waitForRendering(control);
        return control;
    }

    function test_theTitleIsShown(): void {
        const control = makeControl({
            title: "Color scheme"
        });
        const title = findChild(control, "cardTitle");
        verify(title);
        compare(title.text, "Color scheme");
    }

    function test_theCardWearsTheSectionCardColorRole(): void {
        const control = makeControl();
        const card = findChild(control, "cardBackground");
        verify(card);
        tryCompare(card, "color", MpvqcAppearance.palette.sectionCard);
    }

    function test_theContentSitsInsideThePadding(): void {
        const control = makeControl();
        const content = findChild(control, "cardContent");
        verify(content);

        const topLeft = content.mapToItem(control, 0, 0);
        const bottomRight = content.mapToItem(control, content.width, content.height);

        compare(topLeft.x, testCase.expectedPadding);
        compare(control.width - bottomRight.x, testCase.expectedPadding);
        compare(control.implicitHeight - bottomRight.y, testCase.expectedPadding);
    }

    function test_withoutTitleActionsTheTitleSpansTheContentWidth(): void {
        const control = makeControl({
            title: "Color scheme"
        });
        const title = findChild(control, "cardTitle");
        verify(title);
        compare(title.width, control.width - 2 * testCase.expectedPadding);
    }

    function test_withoutATitleTheTitleRowIsGone(): void {
        const titled = makeControl({
            title: "Color scheme"
        });
        const untitled = makeControl();

        const titledContent = findChild(titled, "cardContent");
        const untitledContent = findChild(untitled, "cardContent");
        verify(titledContent);
        verify(untitledContent);

        compare(untitledContent.mapToItem(untitled, 0, 0).y, testCase.expectedPadding);
        verify(titledContent.mapToItem(titled, 0, 0).y > testCase.expectedPadding);
        verify(untitled.implicitHeight < titled.implicitHeight);
    }

    function test_titleGapDoesNotDependOnBodySpacing_data(): var {
        return [
            {
                tag: "flush rows",
                spacing: 0
            },
            {
                tag: "default rows",
                spacing: 5
            },
            {
                tag: "spaced rows",
                spacing: 16
            }
        ];
    }

    function test_titleGapDoesNotDependOnBodySpacing(data): void {
        const control = makeControl({
            title: "Section",
            spacing: data.spacing
        });
        const title = findChild(control, "cardTitle");
        const content = findChild(control, "cardContent");
        verify(title);
        verify(content);

        const titleBottom = title.mapToItem(control, 0, title.height).y;
        const contentTop = content.mapToItem(control, 0, 0).y;
        compare(contentTop - titleBottom, MpvqcConstants.sectionCardTitleSpacing);
    }

    function test_withoutVisibleContentTheTitleHasNoTrailingGap(): void {
        const control = makeControl({
            title: "Section"
        });
        const title = findChild(control, "cardTitle");
        const content = findChild(control, "cardContent");
        verify(title);
        verify(content);

        const originalHeight = control.implicitHeight;
        content.visible = false;
        tryCompare(control, "implicitHeight", title.implicitHeight + 2 * testCase.expectedPadding);

        content.visible = true;
        tryCompare(control, "implicitHeight", originalHeight);
    }

    function test_aTitleActionSitsAtTheTrailingEdgeOfTheTitleRow(): void {
        const control = makeControlWithTitleAction({
            title: "Subtitles"
        });
        const action = findChild(control, "cardTitleAction");
        verify(action);
        const title = findChild(control, "cardTitle");
        verify(title);

        const actionRight = action.mapToItem(control, action.width, 0);
        const titleLeft = title.mapToItem(control, 0, 0);

        compare(control.width - actionRight.x, testCase.expectedPadding);
        verify(titleLeft.x < actionRight.x - action.width);
    }

    function test_aTitleToolTipFollowsTheTitleText_data(): var {
        return [
            {
                tag: "ltr",
                mirrored: false
            },
            {
                tag: "rtl",
                mirrored: true
            }
        ];
    }

    function test_aTitleToolTipFollowsTheTitleText(data): void {
        const control = makeControlWithTitleAction({
            title: "Subtitles",
            titleToolTip: "What subtitles are",
            "LayoutMirroring.enabled": data.mirrored,
            "LayoutMirroring.childrenInherit": true
        });
        const toolTip = findChild(control, "cardTitleToolTip");
        verify(toolTip);
        const title = findChild(control, "cardTitle");
        const action = findChild(control, "cardTitleAction");

        compare(toolTip.toolTipText, "What subtitles are");
        verify(toolTip.visible);
        const iconStart = toolTip.mapToItem(control, 0, 0).x;
        const actionStart = action.mapToItem(control, 0, 0).x;
        const textEnd = title.mapToItem(control, data.mirrored ? title.width - title.contentWidth : title.contentWidth, 0).x;
        const gap = data.mirrored ? textEnd - (iconStart + toolTip.width) : iconStart - textEnd;
        verify(gap >= -bridge.pixelTolerance && gap <= 8 + bridge.pixelTolerance, `the icon should follow the title text at ${textEnd}, not sit ${gap} away`);
        const actionMargin = data.mirrored ? actionStart : control.width - actionStart - action.width;
        verify(bridge.nearlyEqual(actionMargin, testCase.expectedPadding), `the action should keep a margin of ${testCase.expectedPadding}, not ${actionMargin}`);
    }

    function test_withoutATitleToolTipThereIsNoIcon(): void {
        const control = makeControl({
            title: "Subtitles"
        });

        verify(!findChild(control, "cardTitleToolTip").visible);
    }

    Component {
        id: objectUnderTest

        MpvqcSectionCard {
            width: 300

            Rectangle {
                objectName: "cardContent"

                implicitHeight: 40

                Layout.fillWidth: true
            }
        }
    }

    Component {
        id: objectUnderTestWithTitleAction

        MpvqcSectionCard {
            width: 300

            titleActions: [
                Rectangle {
                    objectName: "cardTitleAction"

                    implicitWidth: 20
                    implicitHeight: 20
                }
            ]

            Rectangle {
                objectName: "cardContent"

                implicitHeight: 40

                Layout.fillWidth: true
            }
        }
    }
}
