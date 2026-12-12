# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

import pytest

from mpvqc.comments.services import CommentsSettingsService, default_comment_types, normalize_comment_type

if TYPE_CHECKING:
    from collections.abc import Callable

SHIPPED_TYPES = ["Translation", "Spelling", "Punctuation", "Phrasing", "Timing", "Typeset", "Note"]


@pytest.fixture
def existing_settings_service(read_existing_settings) -> Callable[[str], CommentsSettingsService]:
    def read(content: str) -> CommentsSettingsService:
        return CommentsSettingsService(read_existing_settings(content))

    return read


@pytest.mark.parametrize("comment_type", ["Spelling", " Spelling", "Spelling ", "\tSpelling\n", "\u00a0Spelling\u3000"])
def test_normalize_comment_type_removes_surrounding_whitespace(comment_type):
    assert normalize_comment_type(comment_type) == "Spelling"


def test_normalize_comment_type_keeps_inner_whitespace_and_case():
    assert normalize_comment_type(" Spell  ing ") == "Spell  ing"
    assert normalize_comment_type("spelling") == "spelling"


def test_comment_types_default_to_the_shipped_types(comments_settings_service):
    assert comments_settings_service.comment_types == default_comment_types()


def test_comment_types_set_and_get(comments_settings_service):
    comments_settings_service.comment_types = ["Translation", "Phrasing"]

    assert comments_settings_service.comment_types == ["Translation", "Phrasing"]


def test_comment_types_signal_a_change(comments_settings_service, make_spy):
    spy = make_spy(comments_settings_service.comment_types_changed)

    comments_settings_service.comment_types = ["Translation"]
    assert spy.count() == 1
    assert spy.at(0, 0) == ["Translation"]

    comments_settings_service.comment_types = ["Translation"]
    assert spy.count() == 1


def test_comment_types_write_into_the_common_ini_section(comments_settings_service, ini_section):
    comments_settings_service.comment_types = ["Translation", "Phrasing"]

    assert ini_section("Common")["commentTypes"] == "Translation, Phrasing"


def test_a_cleared_list_stays_empty_instead_of_restoring_the_defaults(comments_settings_service, ini_section):
    comments_settings_service.comment_types = []

    assert comments_settings_service.comment_types == []
    assert ini_section("Common")["commentTypes"] == "@Invalid()"


class ReadCase(NamedTuple):
    name: str
    stored: str
    expected: list[str]


@pytest.mark.parametrize(
    "case",
    [
        ReadCase(name="several", stored="Translation, Phrasing", expected=["Translation", "Phrasing"]),
        ReadCase(name="single", stored="Translation", expected=["Translation"]),
        ReadCase(name="emptied", stored="@Invalid()", expected=[]),
        ReadCase(name="empty-text", stored="", expected=[]),
        ReadCase(name="custom", stored="Custom type", expected=["Custom type"]),
        ReadCase(name="surrounding-whitespace", stored='" Spelling\t", Phrasing', expected=["Spelling", "Phrasing"]),
        ReadCase(name="single-surrounding-whitespace", stored='" Spelling "', expected=["Spelling"]),
        ReadCase(name="repeat-after-trim", stored='Spelling, Phrasing, " Spelling"', expected=["Spelling", "Phrasing"]),
        ReadCase(name="blank-after-trim", stored='Spelling, "  ", Phrasing', expected=["Spelling", "Phrasing"]),
        ReadCase(name="inner-whitespace-and-case", stored="Spell  ing, spelling", expected=["Spell  ing", "spelling"]),
        ReadCase(name="same-type-in-two-languages", stored="Note, Hinweis", expected=["Note", "Hinweis"]),
    ],
    ids=lambda case: case.name,
)
def test_comment_types_stored_by_an_earlier_run_read_on(existing_settings_service, case: ReadCase):
    service = existing_settings_service(f"""
        [Common]
        commentTypes={case.stored}
    """)

    assert service.comment_types == case.expected


def test_reading_comment_types_leaves_the_settings_file_as_stored(read_existing_settings):
    store = read_existing_settings("""
        [Common]
        commentTypes=" Spelling", Spelling, "  "
    """)
    file = Path(store.fileName())
    original = file.read_bytes()

    assert CommentsSettingsService(store).comment_types == ["Spelling"]
    store.sync()

    assert file.read_bytes() == original


def test_missing_comment_types_return_a_fresh_default_list_on_each_read(comments_settings_service, qsettings, make_spy):
    spy = make_spy(comments_settings_service.comment_types_changed)

    first = comments_settings_service.comment_types
    first.clear()
    assert comments_settings_service.comment_types == SHIPPED_TYPES

    comments_settings_service.comment_types = SHIPPED_TYPES.copy()
    assert not qsettings.contains("Common/commentTypes")
    assert spy.count() == 0


class EncodingCase(NamedTuple):
    name: str
    stored: str
    value: list[str]


@pytest.mark.parametrize(
    "case",
    [
        EncodingCase(name="emptied", stored="@Invalid()", value=[]),
        EncodingCase(name="custom", stored="Custom", value=["Custom"]),
    ],
    ids=lambda case: case.name,
)
def test_equal_comment_types_preserve_earlier_run_encoding(read_existing_settings, make_spy, case: EncodingCase):
    store = read_existing_settings(f"[Common]\ncommentTypes={case.stored}\n")
    original = store.value("Common/commentTypes")
    service = CommentsSettingsService(store)
    spy = make_spy(service.comment_types_changed)

    service.comment_types = case.value

    assert store.contains("Common/commentTypes")
    assert store.value("Common/commentTypes") == original
    assert spy.count() == 0


def test_use_comment_types_default_to_on(comments_settings_service):
    assert comments_settings_service.use_comment_types is True


def test_use_comment_types_signal_once_per_change(comments_settings_service, make_spy):
    spy = make_spy(comments_settings_service.use_comment_types_changed)

    comments_settings_service.use_comment_types = False
    assert spy.count() == 1
    assert spy.at(0, 0) is False

    comments_settings_service.use_comment_types = False
    assert spy.count() == 1

    comments_settings_service.use_comment_types = True
    assert spy.count() == 2
    assert spy.at(1, 0) is True


def test_use_comment_types_write_next_to_the_comment_types(comments_settings_service, ini_section):
    comments_settings_service.comment_types = ["Translation"]
    comments_settings_service.use_comment_types = False

    common = ini_section("Common")
    assert common["useCommentTypes"] == "false"
    assert common["commentTypes"] == "Translation"


@pytest.mark.parametrize(
    ("stored", "expected"),
    [
        (True, True),
        (False, False),
        ("true", True),
        ("false", False),
    ],
)
def test_use_comment_types_read_native_and_text_booleans(comments_settings_service, qsettings, stored, expected):
    qsettings.setValue("Common/useCommentTypes", stored)

    assert comments_settings_service.use_comment_types is expected
