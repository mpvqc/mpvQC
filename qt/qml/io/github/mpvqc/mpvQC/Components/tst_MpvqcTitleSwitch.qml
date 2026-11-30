// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtTest

TestCase {
    id: testCase

    name: "MpvqcTitleSwitch"
    width: 400
    height: 400
    visible: true
    when: windowShown

    function makeControl(): MpvqcTitleSwitch {
        const control = createTemporaryObject(objectUnderTest, testCase) as MpvqcTitleSwitch;
        verify(control);
        return control;
    }

    function makeSpy(control: Item): SignalSpy {
        const spy = createTemporaryObject(signalSpy, testCase, {
            target: control,
            signalName: "toggled"
        });
        verify(spy);
        return spy;
    }

    function test_aClickTogglesAndReports(): void {
        const control = makeControl();
        const spy = makeSpy(control);

        mouseClick(control.toggle);

        verify(control.checked);
        compare(spy.count, 1);
    }

    function test_aChangeFromOutsideIsNotReportedAsAToggle(): void {
        const control = makeControl();
        const spy = makeSpy(control);

        control.checked = true;

        verify(control.toggle.checked);
        compare(spy.count, 0);
    }

    function test_theControlDoesNotSetTheTitleRowHeight(): void {
        const control = makeControl();

        compare(control.implicitHeight, 0);
        compare(control.implicitWidth, control.toggle.implicitWidth);
        compare(control.toggle.Accessible.name, "Backup enabled");
    }

    Component {
        id: signalSpy

        SignalSpy {}
    }

    Component {
        id: objectUnderTest

        MpvqcTitleSwitch {
            accessibleName: "Backup enabled"
        }
    }
}
