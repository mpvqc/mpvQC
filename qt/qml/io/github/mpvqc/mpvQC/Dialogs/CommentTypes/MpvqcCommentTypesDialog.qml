// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

import io.github.mpvqc.mpvQC.Components
import io.github.mpvqc.mpvQC.Python
import io.github.mpvqc.mpvQC.Utility

MpvqcDialog {
    id: root
    objectName: "commentTypesDialog"

    readonly property MpvqcCommentTypesDialogViewModel viewModel: MpvqcCommentTypesDialogViewModel {}

    width: Math.min(contentWidth + leftPadding + rightPadding, Math.max(0, (Overlay.overlay?.width ?? 0) - 2 * margins))
    contentWidth: MpvqcConstants.smallDialogContentWidth
    contentHeight: MpvqcConstants.mediumDialogContentHeight
    margins: MpvqcConstants.dialogEdgeMargin
    title: qsTranslate("CommentTypesDialog", "Comment Types")
    standardButtons: Dialog.RestoreDefaults | Dialog.Cancel | Dialog.Ok

    contentItem: ColumnLayout {
        spacing: MpvqcConstants.dialogSectionSpacing

        MpvqcSectionCard {
            objectName: "commentTypesUseCard"

            title: qsTranslate("CommentTypesDialog", "Use comment types")
            //: Tooltip for the "Use comment types" switch. %1 will be the translated comment type 'Note'.
            titleToolTip: qsTranslate("CommentTypesDialog", "When off, comments are added without asking for a type and are saved as '%1'.").arg(qsTranslate("CommentTypes", root.viewModel.fallbackCommentType))
            titleActions: MpvqcTitleSwitch {
                objectName: "commentTypesUseSwitch"

                accessibleName: qsTranslate("CommentTypesDialog", "Use comment types")
                checked: root.viewModel.temporaryUseCommentTypes

                onToggled: root.viewModel.temporaryUseCommentTypes = checked
            }

            Layout.fillWidth: true
            Layout.topMargin: MpvqcConstants.dialogContentTopMargin
        }

        MpvqcFold {
            objectName: "commentTypesFold"

            expanded: root.viewModel.temporaryUseCommentTypes

            Layout.fillWidth: true

            MpvqcSectionCard {
                objectName: "commentTypesCard"

                spacing: 8

                Layout.fillWidth: true

                MpvqcCommentTypesDraftField {
                    id: _draftField

                    validationError: _viewState.validationError
                    addEnabled: _viewState.isAddEnabled

                    Layout.fillWidth: true

                    onAddRequested: _viewState.addType()
                }

                MpvqcCommentTypesListView {
                    id: _listView

                    applyMove: (from, to) => root.viewModel.move(from, to)

                    Layout.fillWidth: true
                    Layout.preferredHeight: 8 * MpvqcConstants.listRowHeight

                    onDeleteRequested: index => _viewState.removeType(index)

                    Component.onCompleted: commentTypes = root.viewModel.commentTypesModel
                }
            }
        }

        Item {
            Layout.fillHeight: true
        }
    }

    onAboutToHide: _listView.cancelReorder()
    onAccepted: root.viewModel.save()
    onReset: {
        if (_viewState.canEdit) {
            root.viewModel.resetToDefaults();
        }
    }

    QtObject {
        id: _viewState

        readonly property string validationError: _draftField.text === "" ? "" : root.viewModel.validateNew(_draftField.text)
        readonly property bool isAddEnabled: _draftField.text !== "" && validationError === ""
        readonly property bool canEdit: !_listView.reordering

        function removeType(index: int): void {
            if (canEdit) {
                root.viewModel.remove(index);
            }
        }

        function addType(): void {
            if (!isAddEnabled || !canEdit) {
                return;
            }
            const index = root.viewModel.append(_draftField.text);
            _listView.positionViewAtIndex(index, ListView.Contain);
            _draftField.clear();
            _draftField.focusInput();
        }
    }
}
