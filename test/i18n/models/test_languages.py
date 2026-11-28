# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

from typing import TYPE_CHECKING

import pytest

from mpvqc.i18n.models import LanguageModelBackend, MpvqcLanguageModel
from mpvqc.i18n.services import InternationalizationService

if TYPE_CHECKING:
    import inject


@pytest.fixture(autouse=True)
def configure_injections(common_bindings_with, internationalization_service):
    def custom_bindings(binder: inject.Binder):
        binder.bind(InternationalizationService, internationalization_service)

    common_bindings_with(custom_bindings)


RESORTED = ("en-US", "de-DE", "es-MX")


def _resorted_identifiers(model: MpvqcLanguageModel) -> list[str]:
    identifiers = (
        model.data(model.index(row, 0), LanguageModelBackend.IdentifierRole) for row in range(model.rowCount())
    )
    return [identifier for identifier in identifiers if identifier in RESORTED]


def test_resorts_when_the_ui_language_changes(qt_app, internationalization_service) -> None:
    internationalization_service.retranslate(qt_app, "en-US")
    model = MpvqcLanguageModel()
    english_order = _resorted_identifiers(model)

    internationalization_service.retranslate(qt_app, "es-MX")
    spanish_order = _resorted_identifiers(model)

    assert english_order == ["en-US", "de-DE", "es-MX"]
    assert spanish_order == ["de-DE", "es-MX", "en-US"]
