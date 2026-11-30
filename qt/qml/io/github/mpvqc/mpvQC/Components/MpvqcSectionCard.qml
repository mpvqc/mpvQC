// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

import io.github.mpvqc.mpvQC.Utility

Item {
    id: root

    property alias title: _title.text
    property alias titleActions: _titleActions.data
    property alias spacing: _body.spacing
    default property alias content: _body.data

    property string titleToolTip
    property int padding: 20
    property int titleBottomMargin: MpvqcConstants.sectionCardTitleSpacing

    implicitHeight: _content.implicitHeight + 2 * root.padding

    Rectangle {
        objectName: "cardBackground"

        anchors.fill: parent
        radius: 20
        color: MpvqcAppearance.palette.sectionCard
    }

    ColumnLayout {
        id: _content

        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.margins: root.padding
        spacing: 0

        RowLayout {
            visible: _title.text !== ""

            Layout.fillWidth: true
            Layout.bottomMargin: _body.hasVisibleContent ? root.titleBottomMargin : 0

            Label {
                id: _title
                objectName: "cardTitle"

                font.weight: Font.DemiBold
                horizontalAlignment: Text.AlignLeft
                wrapMode: Text.Wrap

                Layout.fillWidth: root.titleToolTip === ""
            }

            MpvqcIconLabel {
                objectName: "cardTitleToolTip"

                visible: root.titleToolTip !== ""
                toolTipText: root.titleToolTip

                icon {
                    source: MpvqcIcons.tooltip2
                    width: 18
                    height: 18
                    color: MpvqcAppearance.palette.hint
                }
            }

            Item {
                visible: root.titleToolTip !== ""

                Layout.fillWidth: true
            }

            RowLayout {
                id: _titleActions

                visible: _titleActions.children.length > 0
            }
        }

        ColumnLayout {
            id: _body

            readonly property bool hasVisibleContent: children.some(child => child.visible)

            Layout.fillWidth: true
            Layout.minimumHeight: 0
            Layout.maximumHeight: hasVisibleContent ? Number.POSITIVE_INFINITY : 0
        }
    }
}
