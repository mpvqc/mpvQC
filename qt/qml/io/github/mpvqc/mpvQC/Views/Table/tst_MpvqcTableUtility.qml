// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtTest

TestCase {
    id: testCase

    name: "MpvqcTableUtility"
    width: 100
    height: 100
    visible: true
    when: windowShown

    property Component utilityComponent: Qt.createComponent("MpvqcTableUtility.qml")

    function makeUtility(useLongFormat = false): var {
        const viewModel = createTemporaryObject(viewModelMockComponent, testCase, {
            useLongFormat
        });
        verify(viewModel);
        const utility = createTemporaryObject(utilityComponent, testCase, {
            viewModel
        });
        verify(utility);
        return utility;
    }

    function makeText(text: string, textFormat: int, width: real): var {
        const item = createTemporaryObject(textComponent, testCase, {
            text,
            textFormat,
            width
        });
        verify(item);
        waitForRendering(item);
        return item;
    }

    function test_formatTime_data(): var {
        return [
            {
                tag: "short-format--zero",
                useLongFormat: false,
                milliseconds: 0 * 1000,
                expected: "00:00"
            },
            {
                tag: "short-format--single-second",
                useLongFormat: false,
                milliseconds: 7 * 1000,
                expected: "00:07"
            },
            {
                tag: "short-format--single-minute",
                useLongFormat: false,
                milliseconds: 65 * 1000,
                expected: "01:05"
            },
            {
                tag: "short-format--ten-minutes",
                useLongFormat: false,
                milliseconds: 605 * 1000,
                expected: "10:05"
            },
            {
                tag: "short-format--just-below-one-hour",
                useLongFormat: false,
                milliseconds: 3599 * 1000,
                expected: "59:59"
            },
            {
                tag: "short-format--sub-second-truncates",
                useLongFormat: false,
                milliseconds: 12 * 1000 + 900,
                expected: "00:12"
            },
            {
                tag: "long-format--zero",
                useLongFormat: true,
                milliseconds: 0 * 1000,
                expected: "00:00:00"
            },
            {
                tag: "long-format--single-second",
                useLongFormat: true,
                milliseconds: 7 * 1000,
                expected: "00:00:07"
            },
            {
                tag: "long-format--single-minute",
                useLongFormat: true,
                milliseconds: 65 * 1000,
                expected: "00:01:05"
            },
            {
                tag: "long-format--exactly-one-hour",
                useLongFormat: true,
                milliseconds: 3600 * 1000,
                expected: "01:00:00"
            },
            {
                tag: "long-format--mixed-h-m-s",
                useLongFormat: true,
                milliseconds: 3661 * 1000,
                expected: "01:01:01"
            },
            {
                tag: "long-format--double-digit-hours",
                useLongFormat: true,
                milliseconds: 36000 * 1000,
                expected: "10:00:00"
            }
        ];
    }

    function test_formatTime(data): void {
        const utility = makeUtility(data.useLongFormat);
        compare(utility.formatTime(data.milliseconds), data.expected);
    }

    function test_highlightComment_data(): var {
        return [
            {
                tag: "single-match-wrapped-in-bold-underline",
                comment: "Hello world",
                positions: [6, 11],
                expected: "Hello <b><u>world</u></b>"
            },
            {
                tag: "highlights-every-match",
                comment: "ababab",
                positions: [1, 2, 3, 4, 5, 6],
                expected: "a<b><u>b</u></b>a<b><u>b</u></b>a<b><u>b</u></b>"
            },
            {
                tag: "highlights-adjacent-matches",
                comment: "aaaa",
                positions: [0, 2, 2, 4],
                expected: "<b><u>aa</u></b><b><u>aa</u></b>"
            },
            {
                tag: "no-positions-returns-comment-unchanged",
                comment: "Hello world",
                positions: [],
                expected: "Hello world"
            },
            {
                tag: "positions-count-utf16-units",
                comment: "a\ud83d\ude00b",
                positions: [3, 4],
                expected: "a\ud83d\ude00<b><u>b</u></b>"
            },
            {
                tag: "no-positions-still-escapes-markup",
                comment: '<img src="https://example.invalid/image.png"> &amp;',
                positions: [],
                expected: '&lt;img src="https://example.invalid/image.png"&gt; &amp;amp;'
            },
            {
                tag: "escapes-markup-around-a-match",
                comment: '<img src="https://example.invalid/image.png"> needle &',
                positions: [46, 52],
                expected: '&lt;img src="https://example.invalid/image.png"&gt; <b><u>needle</u></b> &amp;'
            },
            {
                tag: "escapes-matched-ampersands-and-angle-brackets",
                comment: "Before A&B <tag> after",
                positions: [7, 16],
                expected: "Before <b><u>A&amp;B &lt;tag&gt;</u></b> after"
            },
            {
                tag: "highlights-literal-entity-spelling",
                comment: "&amp; &",
                positions: [0, 5],
                expected: "<b><u>&amp;amp;</u></b> &amp;"
            },
            {
                tag: "positions-count-the-comment-not-its-entities",
                comment: "& < > x",
                positions: [6, 7],
                expected: "&amp; &lt; &gt; <b><u>x</u></b>"
            },
            {
                tag: "highlights-inside-literal-markup",
                comment: "<b>B</b>",
                positions: [1, 2, 3, 4, 6, 7],
                expected: "&lt;<b><u>b</u></b>&gt;<b><u>B</u></b>&lt;/<b><u>b</u></b>&gt;"
            },
            {
                tag: "preserves-whitespace-around-and-inside-matches",
                comment: "  A\tB \u00a0  A\tB  ",
                positions: [2, 5, 9, 12],
                expected: "&#32; <b><u>A&#9;B</u></b> &#160;&#32; <b><u>A&#9;B</u></b>&#32;&#32;"
            },
            {
                tag: "match-splits-whitespace-run",
                comment: "a   b",
                positions: [3, 5],
                expected: "a&#32;&#32;<b><u> b</u></b>"
            }
        ];
    }

    function test_highlightComment(data): void {
        const utility = makeUtility();
        compare(utility.highlightComment(data.comment, data.positions), data.expected);
    }

    function test_highlightComment_rendersLikePlainText_data(): var {
        return [
            {
                tag: "keeps-every-whitespace-character",
                comment: "  a   b\u00a0 \u00a0c\td  ",
                width: 1000,
                lineCount: 1
            },
            {
                tag: "breaks-only-after-whitespace-runs",
                comment: "a   b\u00a0c  d",
                width: 1,
                lineCount: 3
            }
        ];
    }

    function test_highlightComment_rendersLikePlainText(data): void {
        const utility = makeUtility();
        const styled = makeText(utility.highlightComment(data.comment, []), Text.StyledText, data.width);
        const plain = makeText(data.comment, Text.PlainText, data.width);
        compare(plain.lineCount, data.lineCount);
        compare(styled.lineCount, data.lineCount);
        compare(styled.contentWidth, plain.contentWidth);
    }

    Component {
        id: viewModelMockComponent

        QtObject {
            property bool useLongFormat: false
        }
    }

    Component {
        id: textComponent

        Text {
            wrapMode: Text.WordWrap
        }
    }
}
