# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

from typing import NamedTuple

import inject
import pytest

from mpvqc.comments.services import (
    CommentsService,
    CommentsSettingsService,
    CommentTypesPolicyInputs,
    CommentTypesPolicyProps,
    CommentTypesPolicyService,
    derive_comment_types_policy_props,
)
from mpvqc.shared import Comment


@pytest.fixture
def comments_service() -> CommentsService:
    return inject.instance(CommentsService)


@pytest.fixture(autouse=True)
def configure_inject(common_bindings_with, comments_settings_service):
    def custom_bindings(binder: inject.Binder):
        binder.bind(CommentsSettingsService, comments_settings_service)

    common_bindings_with(custom_bindings)


@pytest.fixture(autouse=True)
def configured_types(comments_settings_service):
    comments_settings_service.comment_types = ["Translation", "Spelling"]


@pytest.fixture
def policy() -> CommentTypesPolicyService:
    return CommentTypesPolicyService()


@pytest.fixture
def spy_notifies(make_spy):
    def _spy(policy: CommentTypesPolicyService) -> dict:
        return {
            "displayable_comment_types": make_spy(policy.displayable_comment_types_changed),
            "type_column_shown": make_spy(policy.type_column_shown_changed),
        }

    return _spy


def emissions(spies: dict) -> dict[str, int]:
    return {name: spy.count() for name, spy in spies.items()}


class DerivationCase(NamedTuple):
    name: str
    inputs: CommentTypesPolicyInputs
    expected: CommentTypesPolicyProps


DERIVATION_CASES = [
    DerivationCase(
        name="in-use-empty",
        inputs=CommentTypesPolicyInputs(
            configured_comment_types=frozenset({"Spelling", "Note"}),
            distinct_comment_types=frozenset(),
            use_comment_types=True,
        ),
        expected=CommentTypesPolicyProps(
            displayable_comment_types=frozenset({"Spelling", "Note"}),
            type_column_shown=True,
        ),
    ),
    DerivationCase(
        name="in-use-all-note",
        inputs=CommentTypesPolicyInputs(
            configured_comment_types=frozenset({"Spelling", "Note"}),
            distinct_comment_types=frozenset({"Note"}),
            use_comment_types=True,
        ),
        expected=CommentTypesPolicyProps(
            displayable_comment_types=frozenset({"Spelling", "Note"}),
            type_column_shown=True,
        ),
    ),
    DerivationCase(
        name="in-use-other-type",
        inputs=CommentTypesPolicyInputs(
            configured_comment_types=frozenset({"Spelling", "Note"}),
            distinct_comment_types=frozenset({"Note", "Spelling"}),
            use_comment_types=True,
        ),
        expected=CommentTypesPolicyProps(
            displayable_comment_types=frozenset({"Spelling", "Note"}),
            type_column_shown=True,
        ),
    ),
    DerivationCase(
        name="not-in-use-empty",
        inputs=CommentTypesPolicyInputs(
            configured_comment_types=frozenset({"Spelling", "Note"}),
            distinct_comment_types=frozenset(),
            use_comment_types=False,
        ),
        expected=CommentTypesPolicyProps(
            displayable_comment_types=frozenset({"Spelling", "Note"}),
            type_column_shown=False,
        ),
    ),
    DerivationCase(
        name="not-in-use-all-note",
        inputs=CommentTypesPolicyInputs(
            configured_comment_types=frozenset({"Spelling", "Note"}),
            distinct_comment_types=frozenset({"Note"}),
            use_comment_types=False,
        ),
        expected=CommentTypesPolicyProps(
            displayable_comment_types=frozenset({"Spelling", "Note"}),
            type_column_shown=False,
        ),
    ),
    DerivationCase(
        name="not-in-use-all-note-unconfigured",
        inputs=CommentTypesPolicyInputs(
            configured_comment_types=frozenset({"Spelling"}),
            distinct_comment_types=frozenset({"Note"}),
            use_comment_types=False,
        ),
        expected=CommentTypesPolicyProps(
            displayable_comment_types=frozenset({"Spelling", "Note"}),
            type_column_shown=False,
        ),
    ),
    DerivationCase(
        name="not-in-use-configured-type",
        inputs=CommentTypesPolicyInputs(
            configured_comment_types=frozenset({"Spelling", "Note"}),
            distinct_comment_types=frozenset({"Note", "Spelling"}),
            use_comment_types=False,
        ),
        expected=CommentTypesPolicyProps(
            displayable_comment_types=frozenset({"Spelling", "Note"}),
            type_column_shown=True,
        ),
    ),
    DerivationCase(
        name="not-in-use-unknown-type",
        inputs=CommentTypesPolicyInputs(
            configured_comment_types=frozenset({"Spelling", "Note"}),
            distinct_comment_types=frozenset({"CustomType"}),
            use_comment_types=False,
        ),
        expected=CommentTypesPolicyProps(
            displayable_comment_types=frozenset({"Spelling", "Note", "CustomType"}),
            type_column_shown=True,
        ),
    ),
]


@pytest.mark.parametrize("case", DERIVATION_CASES, ids=lambda case: case.name)
def test_derive_comment_types_policy_props(case):
    assert derive_comment_types_policy_props(case.inputs) == case.expected


def test_state_is_read_at_construction(comments_settings_service, comments_service):
    comments_settings_service.use_comment_types = False
    comments_service.add_row(time=0, comment_type="Note")

    policy = CommentTypesPolicyService()

    assert policy.displayable_comment_types == frozenset({"Translation", "Spelling", "Note"})
    assert not policy.type_column_shown

    comments_service.add_row(time=1, comment_type="CustomType")

    policy = CommentTypesPolicyService()

    assert policy.displayable_comment_types == frozenset({"Translation", "Spelling", "Note", "CustomType"})
    assert policy.type_column_shown


def test_unknown_type_entering_and_leaving_document_emits(policy, comments_service, spy_notifies):
    spies = spy_notifies(policy)

    comments_service.add_row(time=0, comment_type="CustomType")

    assert policy.displayable_comment_types == frozenset({"Translation", "Spelling", "CustomType"})
    assert emissions(spies) == {"displayable_comment_types": 1, "type_column_shown": 0}
    assert spies["displayable_comment_types"].at(invocation=0, argument=0) == frozenset(
        {"Translation", "Spelling", "CustomType"}
    )

    comments_service.remove_row(0)

    assert policy.displayable_comment_types == frozenset({"Translation", "Spelling"})
    assert emissions(spies) == {"displayable_comment_types": 2, "type_column_shown": 0}
    assert spies["displayable_comment_types"].at(invocation=1, argument=0) == frozenset({"Translation", "Spelling"})


def test_configured_type_list_change_emits(policy, comments_settings_service, spy_notifies):
    spies = spy_notifies(policy)

    comments_settings_service.comment_types = ["Translation", "Spelling", "Timing"]

    assert policy.displayable_comment_types == frozenset({"Translation", "Spelling", "Timing"})
    assert emissions(spies) == {"displayable_comment_types": 1, "type_column_shown": 0}
    assert spies["displayable_comment_types"].at(invocation=0, argument=0) == frozenset(
        {"Translation", "Spelling", "Timing"}
    )

    comments_settings_service.comment_types = ["Translation"]

    assert policy.displayable_comment_types == frozenset({"Translation"})
    assert emissions(spies) == {"displayable_comment_types": 2, "type_column_shown": 0}
    assert spies["displayable_comment_types"].at(invocation=1, argument=0) == frozenset({"Translation"})


def test_mutation_keeping_types_does_not_emit(policy, comments_service, spy_notifies):
    comments_service.add_row(time=0, comment_type="CustomType")
    spies = spy_notifies(policy)

    comments_service.update_comment(row=0, comment="Edited")

    assert emissions(spies) == {"displayable_comment_types": 0, "type_column_shown": 0}


def test_adding_comment_with_configured_type_does_not_emit(policy, comments_service, spy_notifies):
    spies = spy_notifies(policy)

    comments_service.add_row(time=0, comment_type="Spelling")

    assert emissions(spies) == {"displayable_comment_types": 0, "type_column_shown": 0}


def test_reordering_configured_types_does_not_emit(policy, comments_settings_service, spy_notifies):
    spies = spy_notifies(policy)

    comments_settings_service.comment_types = ["Spelling", "Translation"]

    assert emissions(spies) == {"displayable_comment_types": 0, "type_column_shown": 0}


def test_removing_configured_type_still_in_document_does_not_emit(
    policy, comments_settings_service, comments_service, spy_notifies
):
    comments_service.add_row(time=0, comment_type="Spelling")
    spies = spy_notifies(policy)

    comments_settings_service.comment_types = ["Translation"]

    assert policy.displayable_comment_types == frozenset({"Translation", "Spelling"})
    assert emissions(spies) == {"displayable_comment_types": 0, "type_column_shown": 0}


def test_removing_configured_type_keeps_it_on_comments(policy, comments_settings_service, comments_service):
    comments_service.add_row(time=0, comment_type="Spelling")

    comments_settings_service.comment_types = ["Translation"]

    assert comments_service.comment_at(0).comment_type == "Spelling"


def test_type_column_follows_the_setting(policy, comments_settings_service, comments_service, spy_notifies):
    comments_service.add_row(time=0, comment_type="Note")
    spies = spy_notifies(policy)

    comments_settings_service.use_comment_types = False

    assert not policy.type_column_shown
    assert emissions(spies) == {"displayable_comment_types": 0, "type_column_shown": 1}
    assert spies["type_column_shown"].at(invocation=0, argument=0) is False

    comments_settings_service.use_comment_types = True

    assert policy.type_column_shown
    assert emissions(spies) == {"displayable_comment_types": 0, "type_column_shown": 2}
    assert spies["type_column_shown"].at(invocation=1, argument=0) is True


def test_type_column_stays_shown_when_setting_turns_off_over_typed_comments(
    policy, comments_settings_service, comments_service, spy_notifies
):
    comments_service.add_row(time=0, comment_type="Spelling")
    spies = spy_notifies(policy)

    comments_settings_service.use_comment_types = False

    assert policy.type_column_shown
    assert emissions(spies) == {"displayable_comment_types": 0, "type_column_shown": 0}


def test_type_column_appears_on_import_and_hides_with_last_differing_comment(
    policy, comments_settings_service, comments_service, spy_notifies
):
    comments_settings_service.use_comment_types = False
    comments_service.add_row(time=0, comment_type="Note")
    spies = spy_notifies(policy)

    comments_service.import_comments(
        (
            Comment(time=1, comment_type="Spelling", comment=""),
            Comment(time=2, comment_type="CustomType", comment=""),
        )
    )

    assert policy.type_column_shown
    assert emissions(spies) == {"displayable_comment_types": 1, "type_column_shown": 1}

    comments_service.remove_row(2)

    assert policy.type_column_shown
    assert emissions(spies) == {"displayable_comment_types": 2, "type_column_shown": 1}

    comments_service.update_comment_type(row=1, comment_type="Note")

    assert not policy.type_column_shown
    assert emissions(spies) == {"displayable_comment_types": 2, "type_column_shown": 2}
    assert spies["type_column_shown"].at(invocation=1, argument=0) is False


def test_type_column_observer_reads_settled_displayable_types(policy, comments_settings_service, comments_service):
    comments_settings_service.use_comment_types = False
    observed: list[tuple[bool, frozenset[str]]] = []
    policy.type_column_shown_changed.connect(
        lambda _: observed.append((policy.type_column_shown, policy.displayable_comment_types))
    )

    comments_service.add_row(time=0, comment_type="CustomType")

    assert observed == [(True, frozenset({"Translation", "Spelling", "CustomType"}))]
