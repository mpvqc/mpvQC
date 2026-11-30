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
        name="no-comments",
        inputs=CommentTypesPolicyInputs(
            configured_comment_types=frozenset({"Spelling", "Note"}),
            distinct_comment_types=frozenset(),
        ),
        expected=CommentTypesPolicyProps(
            displayable_comment_types=frozenset({"Spelling", "Note"}),
        ),
    ),
    DerivationCase(
        name="configured-type",
        inputs=CommentTypesPolicyInputs(
            configured_comment_types=frozenset({"Spelling", "Note"}),
            distinct_comment_types=frozenset({"Spelling"}),
        ),
        expected=CommentTypesPolicyProps(
            displayable_comment_types=frozenset({"Spelling", "Note"}),
        ),
    ),
    DerivationCase(
        name="unknown-type",
        inputs=CommentTypesPolicyInputs(
            configured_comment_types=frozenset({"Spelling", "Note"}),
            distinct_comment_types=frozenset({"CustomType"}),
        ),
        expected=CommentTypesPolicyProps(
            displayable_comment_types=frozenset({"Spelling", "Note", "CustomType"}),
        ),
    ),
]


@pytest.mark.parametrize("case", DERIVATION_CASES, ids=lambda case: case.name)
def test_derive_comment_types_policy_props(case):
    assert derive_comment_types_policy_props(case.inputs) == case.expected


def test_state_is_read_at_construction(comments_service):
    comments_service.add_row(time=0, comment_type="Spelling")
    comments_service.add_row(time=1, comment_type="CustomType")

    policy = CommentTypesPolicyService()

    assert policy.displayable_comment_types == frozenset({"Translation", "Spelling", "CustomType"})


def test_unknown_type_entering_and_leaving_document_emits(policy, comments_service, spy_notifies):
    spies = spy_notifies(policy)

    comments_service.add_row(time=0, comment_type="CustomType")

    assert policy.displayable_comment_types == frozenset({"Translation", "Spelling", "CustomType"})
    assert emissions(spies) == {"displayable_comment_types": 1}
    assert spies["displayable_comment_types"].at(invocation=0, argument=0) == frozenset(
        {"Translation", "Spelling", "CustomType"}
    )

    comments_service.remove_row(0)

    assert policy.displayable_comment_types == frozenset({"Translation", "Spelling"})
    assert emissions(spies) == {"displayable_comment_types": 2}
    assert spies["displayable_comment_types"].at(invocation=1, argument=0) == frozenset({"Translation", "Spelling"})


def test_configured_type_list_change_emits(policy, comments_settings_service, spy_notifies):
    spies = spy_notifies(policy)

    comments_settings_service.comment_types = ["Translation", "Spelling", "Timing"]

    assert policy.displayable_comment_types == frozenset({"Translation", "Spelling", "Timing"})
    assert emissions(spies) == {"displayable_comment_types": 1}
    assert spies["displayable_comment_types"].at(invocation=0, argument=0) == frozenset(
        {"Translation", "Spelling", "Timing"}
    )

    comments_settings_service.comment_types = ["Translation"]

    assert policy.displayable_comment_types == frozenset({"Translation"})
    assert emissions(spies) == {"displayable_comment_types": 2}
    assert spies["displayable_comment_types"].at(invocation=1, argument=0) == frozenset({"Translation"})


def test_mutation_keeping_types_does_not_emit(policy, comments_service, spy_notifies):
    comments_service.add_row(time=0, comment_type="CustomType")
    spies = spy_notifies(policy)

    comments_service.update_comment(row=0, comment="Edited")

    assert emissions(spies) == {"displayable_comment_types": 0}


def test_adding_comment_with_configured_type_does_not_emit(policy, comments_service, spy_notifies):
    spies = spy_notifies(policy)

    comments_service.add_row(time=0, comment_type="Spelling")

    assert emissions(spies) == {"displayable_comment_types": 0}


def test_reordering_configured_types_does_not_emit(policy, comments_settings_service, spy_notifies):
    spies = spy_notifies(policy)

    comments_settings_service.comment_types = ["Spelling", "Translation"]

    assert emissions(spies) == {"displayable_comment_types": 0}


def test_removing_configured_type_still_in_document_does_not_emit(
    policy, comments_settings_service, comments_service, spy_notifies
):
    comments_service.add_row(time=0, comment_type="Spelling")
    spies = spy_notifies(policy)

    comments_settings_service.comment_types = ["Translation"]

    assert policy.displayable_comment_types == frozenset({"Translation", "Spelling"})
    assert emissions(spies) == {"displayable_comment_types": 0}


def test_removing_configured_type_keeps_it_on_comments(policy, comments_settings_service, comments_service):
    comments_service.add_row(time=0, comment_type="Spelling")

    comments_settings_service.comment_types = ["Translation"]

    assert comments_service.comment_at(0).comment_type == "Spelling"
