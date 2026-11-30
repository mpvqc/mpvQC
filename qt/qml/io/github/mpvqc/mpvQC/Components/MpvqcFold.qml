// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts

Item {
    id: root

    property alias spacing: _content.spacing
    default property alias content: _content.data

    property bool expanded: true

    readonly property int _animationDuration: 220

    // The fold reaches its size while its owner builds or stays hidden, and that is not motion
    // anybody asked for: only folding and unfolding in view animates
    property bool _folding: false

    implicitHeight: root.expanded ? _content.implicitHeight : 0
    clip: true
    enabled: root.expanded
    opacity: root.expanded ? 1 : 0

    // A layout sizes an item without an implicit height by its current height, which would hold the fold open.
    Layout.preferredHeight: root.implicitHeight

    onExpandedChanged: root._folding = root.visible

    ColumnLayout {
        id: _content

        width: parent.width
        visible: root.expanded || root.height > 0
    }

    Behavior on implicitHeight {
        enabled: root._folding

        NumberAnimation {
            duration: root._animationDuration
            easing.type: Easing.OutCubic
        }
    }

    Behavior on opacity {
        enabled: root._folding

        NumberAnimation {
            duration: root._animationDuration
        }
    }
}
