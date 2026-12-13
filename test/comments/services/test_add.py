# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

from mpvqc.comments.services import NoViewAction, QuickSelection, QuickSelectionAndEdit
from mpvqc.shared import Comment


def test_add_comment(comments):
    assert comments.count == 5
    comments.add_row(0, "comment type")
    assert comments.count == 6


def test_add_comment_sorts_model(comments):
    custom_comment_type = "my custom comment type"

    comments.add_row(7, custom_comment_type)

    actual = comments.comment_at(2).comment_type
    assert custom_comment_type == actual


def test_add_comment_fires_signals(comments, make_spy):
    spy = make_spy(comments.view_action)

    comments.add_row(0, "comment type")

    assert spy.count() == 1
    assert isinstance(spy.at(invocation=0, argument=0), QuickSelectionAndEdit)


def test_add_comment_undo_redo(comments):
    assert comments.count == 5

    comments.add_row(99, "undo redo comment type")
    assert comments.count == 6
    comment = comments.comments()[-1]
    assert comment.comment_type == "undo redo comment type"

    comments.undo()
    assert comments.count == 5
    comment = comments.comments()[-1]
    assert comment.comment_type != "undo redo comment type"

    comments.redo()
    assert comments.count == 6
    comment = comments.comments()[-1]
    assert comment.comment_type == "undo redo comment type"


def test_add_comment_undo_redo_sorts_model(comments):
    comments.add_row(7, "undo redo comment type")
    expected = ["commentType", "commentType", "undo redo comment type", "commentType", "commentType", "commentType"]
    assert expected == [ct.comment_type for ct in comments.comments()]

    comments.undo()
    expected = ["commentType", "commentType", "commentType", "commentType", "commentType"]
    assert expected == [ct.comment_type for ct in comments.comments()]

    comments.redo()
    expected = ["commentType", "commentType", "undo redo comment type", "commentType", "commentType", "commentType"]
    assert expected == [ct.comment_type for ct in comments.comments()]


def test_add_comment_undo_redo_fires_signals(comments, make_spy):
    spy = make_spy(comments.view_action)

    comments.add_row(99, "undo redo comment type")

    assert spy.count() == 1
    assert spy.at(invocation=0, argument=0) == QuickSelectionAndEdit(row=5)

    spy.reset()
    comments.undo()

    assert spy.count() == 1
    assert spy.at(invocation=0, argument=0) == NoViewAction()

    spy.reset()
    comments.redo()

    assert spy.count() == 1
    assert spy.at(invocation=0, argument=0) == QuickSelection(row=5)


def test_add_row_stores_normalized_time_and_type(make_comments):
    comments = make_comments(set_comments=[])

    comments.add_row(-5, "  ")
    comments.add_row(360_000_000, " Spelling ")

    assert comments.comments() == (
        Comment(time=0, comment_type="Note", comment=""),
        Comment(time=359_999_999, comment_type="Spelling", comment=""),
    )
