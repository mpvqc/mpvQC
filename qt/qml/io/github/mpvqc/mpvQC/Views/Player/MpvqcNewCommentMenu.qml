// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls

import io.github.mpvqc.mpvQC.Components
import io.github.mpvqc.mpvQC.Python

MpvqcPositionedMenu {
    id: root
    objectName: "newCommentMenu"

    property var viewModel: MpvqcCommentNewCommentMenuViewModel {}

    signal commentTypeChosen(commentType: string)
    signal commentWithoutTypeRequested

    function requestByKey(): void {
        if (viewModel.useCommentTypes) {
            popup();
            currentIndex = 0;
        } else {
            commentWithoutTypeRequested();
        }
    }

    function requestByPointer(): void {
        popup();
    }

    function calculatePosition(): point {
        const global = viewModel.cursorPosition();
        return parent.mapFromGlobal(global);
    }

    visible: false
    exit: null

    onAboutToShow: {
        viewModel.pausePlayer();
    }

    onClosed: {
        visible = false;
    }

    Repeater {
        model: root.viewModel.useCommentTypes ? root.viewModel.commentTypes : []

        MpvqcPlainTextMenuItem {
            required property string modelData

            literalText: qsTranslate("CommentTypes", modelData)

            onTriggered: {
                root.deferToOnClose = () => root.commentTypeChosen(modelData);
            }
        }
    }

    Repeater {
        model: root.viewModel.useCommentTypes ? 0 : 1

        MenuItem {
            //: Menu on right click on the video, shown while comment types are not in use
            text: qsTranslate("MainWindow", "Add Comment")

            onTriggered: {
                root.deferToOnClose = () => root.commentWithoutTypeRequested();
            }
        }
    }
}
