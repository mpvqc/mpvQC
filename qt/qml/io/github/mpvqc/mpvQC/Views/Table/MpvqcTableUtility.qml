// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

pragma Singleton

import QtQuick

import io.github.mpvqc.mpvQC.Python

QtObject {
    // Mutable, not readonly: the QML test harness swaps in a fresh view model per test.
    property var viewModel: MpvqcCommentTableTimeFormatViewModel {}

    readonly property bool useLongFormat: viewModel.useLongFormat
    readonly property var _reStyledTextSpecial: /[&<>\s]/g

    function formatTime(inputMilliseconds: real): string {
        const inputSeconds = Math.floor(inputMilliseconds / 1000);
        const hours = Math.floor(inputSeconds / 3600);
        const minutes = Math.floor((inputSeconds % 3600) / 60);
        const seconds = Math.floor(inputSeconds % 60);

        const h = hours < 10 ? '0' + hours : '' + hours;
        const m = minutes < 10 ? '0' + minutes : '' + minutes;
        const s = seconds < 10 ? '0' + seconds : '' + seconds;

        return useLongFormat ? h + ':' + m + ':' + s : m + ':' + s;
    }

    /**
     * `matchPositions` is what the search box view model returns for the comment.
     */
    function highlightComment(comment: string, matchPositions: var): string {
        let result = "";
        let end = 0;
        for (let i = 0; i < matchPositions.length; i += 2) {
            const matchStart = matchPositions[i];
            const matchEnd = matchPositions[i + 1];
            result += _styledSlice(comment, end, matchStart);
            result += `<b><u>${_styledSlice(comment, matchStart, matchEnd)}</u></b>`;
            end = matchEnd;
        }
        return result + _styledSlice(comment, end, comment.length);
    }

    /**
     * Qt's styled text parser collapses raw whitespace runs and drops raw whitespace at
     * the start and end, but keeps entities as is. A raw space survives only as the last
     * of a run inside the comment, so only that one stays raw, which spares the parser an
     * entity per word gap. Takes the whole comment because a run can cross a match boundary.
     */
    function _styledSlice(comment: string, start: int, end: int): string {
        return comment.slice(start, end).replace(_reStyledTextSpecial, (character, offset) => {
            switch (character) {
            case "&":
                return "&amp;";
            case "<":
                return "&lt;";
            case ">":
                return "&gt;";
            }
            const index = start + offset;
            const endsInnerSpaceRun = character === " " && index > 0 && index < comment.length - 1 && comment[index + 1] !== " ";
            return endsInnerSpaceRun ? " " : `&#${character.charCodeAt(0)};`;
        });
    }
}
