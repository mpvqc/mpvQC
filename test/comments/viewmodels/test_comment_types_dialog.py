# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

from typing import TYPE_CHECKING
from unittest.mock import MagicMock

import pytest

from mpvqc.comments.services import CommentsSettingsService, default_comment_types
from mpvqc.comments.viewmodels import MpvqcCommentTypesDialogViewModel

if TYPE_CHECKING:
    import inject


@pytest.fixture
def comment_types():
    return ["CommentType 1", "CommentType 2", "CommentType 3", "CommentType 4", "CommentType 5"]


@pytest.fixture
def settings_service_mock(comment_types):
    mock = MagicMock(spec_set=CommentsSettingsService)
    mock.comment_types = comment_types.copy()
    mock.use_comment_types = True
    return mock


@pytest.fixture(autouse=True)
def configure_inject(
    common_bindings_with,
    settings_service_mock,
):
    def custom_bindings(binder: inject.Binder):
        binder.bind(CommentsSettingsService, settings_service_mock)

    common_bindings_with(custom_bindings)


@pytest.fixture
def view_model() -> MpvqcCommentTypesDialogViewModel:
    # noinspection PyCallingNonCallable
    return MpvqcCommentTypesDialogViewModel()


def test_initial_model_state(view_model, comment_types):
    assert view_model.commentTypesModel.rowCount() == len(comment_types)
    assert view_model.commentTypesModel.stringList() == comment_types


def test_validate_new_checks_the_unsaved_list(view_model):
    assert not view_model.validateNew("New Type")

    view_model.append("New Type")

    assert view_model.validateNew("New Type")


def test_append_adds_item_and_returns_new_index(view_model, comment_types):
    new_index = view_model.append("New Type")
    assert new_index == len(comment_types)
    assert view_model.commentTypesModel.stringList()[-1] == "New Type"


def test_append_adds_the_type_without_surrounding_whitespace(view_model):
    view_model.append(" New Type\t")

    assert view_model.commentTypesModel.stringList()[-1] == "New Type"


def test_validate_new_refuses_an_unsaved_type_that_differs_by_surrounding_whitespace(view_model):
    view_model.append("New Type ")

    assert view_model.validateNew(" New Type") == "Comment type already exists"


def test_remove_deletes_the_row(view_model, comment_types):
    view_model.remove(1)
    assert view_model.commentTypesModel.stringList() == [comment_types[0], *comment_types[2:]]


@pytest.mark.parametrize(
    ("from_index", "to_index"),
    [
        (2, 1),
        (1, 2),
        (0, 1),
        (1, 0),
    ],
)
def test_move_swaps_neighbors(view_model, comment_types, from_index, to_index):
    expected = list(comment_types)
    expected[from_index], expected[to_index] = expected[to_index], expected[from_index]

    view_model.move(from_index, to_index)

    assert view_model.commentTypesModel.stringList() == expected


@pytest.mark.parametrize(
    ("from_index", "to_index"),
    [
        (0, 0),
        (-1, 0),
        (0, -1),
        (99, 0),
        (0, 99),
    ],
)
def test_move_no_op_on_invalid_input(view_model, comment_types, from_index, to_index):
    view_model.move(from_index, to_index)
    assert view_model.commentTypesModel.stringList() == comment_types


def test_fallback_comment_type_is_the_shipped_note(view_model):
    assert view_model.fallbackCommentType == "Note"
    assert view_model.fallbackCommentType in default_comment_types()


@pytest.mark.parametrize("stored", [True, False])
def test_switch_starts_at_the_stored_setting(settings_service_mock, stored):
    settings_service_mock.use_comment_types = stored
    view_model = MpvqcCommentTypesDialogViewModel()
    assert view_model.temporaryUseCommentTypes is stored


def test_switch_notifies_once_per_change(view_model, make_spy):
    spy = make_spy(view_model.temporaryUseCommentTypesChanged)

    view_model.setProperty("temporaryUseCommentTypes", False)
    view_model.setProperty("temporaryUseCommentTypes", False)

    assert spy.count() == 1
    assert spy.at(0, 0) is False
    assert view_model.temporaryUseCommentTypes is False


def test_toggling_the_switch_leaves_settings_and_draft_alone(view_model, settings_service_mock, comment_types):
    view_model.append("New Type")

    view_model.setProperty("temporaryUseCommentTypes", False)
    view_model.setProperty("temporaryUseCommentTypes", True)

    assert view_model.commentTypesModel.stringList() == [*comment_types, "New Type"]
    assert settings_service_mock.use_comment_types is True
    assert settings_service_mock.comment_types == comment_types


def test_save_writes_list_and_switch_to_settings(view_model, settings_service_mock, comment_types):
    view_model.append("New Type")
    view_model.setProperty("temporaryUseCommentTypes", False)

    view_model.save()

    assert settings_service_mock.comment_types == [*comment_types, "New Type"]
    assert settings_service_mock.use_comment_types is False


def test_reset_to_defaults_resets_list_and_switch_in_the_draft_only(
    view_model, settings_service_mock, comment_types, make_spy
):
    view_model.append("Garbage")
    view_model.setProperty("temporaryUseCommentTypes", False)
    settings_service_mock.use_comment_types = False
    spy = make_spy(view_model.temporaryUseCommentTypesChanged)

    view_model.resetToDefaults()

    assert view_model.commentTypesModel.stringList() == default_comment_types()
    assert view_model.temporaryUseCommentTypes is True
    assert spy.count() == 1
    assert settings_service_mock.comment_types == comment_types
    assert not settings_service_mock.use_comment_types
