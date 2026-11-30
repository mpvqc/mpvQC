// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Controls

Item {
    id: root

    required property string accessibleName

    readonly property alias toggle: _switch
    property alias checked: _switch.checked

    signal toggled

    // Keep the full hit area without letting the control set the title row's height.
    implicitWidth: _switch.implicitWidth

    Switch {
        id: _switch

        anchors.centerIn: parent

        Accessible.name: root.accessibleName

        onToggled: root.toggled()
    }
}
