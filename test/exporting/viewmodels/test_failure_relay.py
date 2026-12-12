# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

from typing import TYPE_CHECKING

import pytest

from mpvqc.exporting.services import ExportService
from mpvqc.exporting.viewmodels import MpvqcExportFailureRelayViewModel

if TYPE_CHECKING:
    import inject


@pytest.fixture
def export_service(qt_app) -> ExportService:
    return ExportService()


@pytest.fixture
def view_model(common_bindings_with, export_service) -> MpvqcExportFailureRelayViewModel:
    def custom_bindings(binder: inject.Binder):
        binder.bind(ExportService, export_service)

    common_bindings_with(custom_bindings)
    # noinspection PyCallingNonCallable
    return MpvqcExportFailureRelayViewModel()


def test_failed_save_is_relayed_with_its_reason(view_model, export_service, make_spy):
    spy = make_spy(view_model.saveFailed)

    export_service.save_failed.emit("reason")

    assert spy.count() == 1
    assert spy.at(0, 0) == "reason"


def test_failed_export_is_relayed_with_its_reason(view_model, export_service, make_spy):
    spy = make_spy(view_model.exportFailed)

    export_service.export_failed.emit("reason")

    assert spy.count() == 1
    assert spy.at(0, 0) == "reason"


def test_failed_export_template_is_relayed_with_its_message_and_line(view_model, export_service, make_spy):
    spy = make_spy(view_model.exportTemplateFailed)

    export_service.export_template_failed.emit("message", 42)

    assert spy.count() == 1
    assert spy.at(0, 0) == "message"
    assert spy.at(0, 1) == 42


def test_failed_backup_is_relayed_with_its_reason(view_model, export_service, make_spy):
    spy = make_spy(view_model.backupFailed)

    export_service.backup_failed.emit("reason")

    assert spy.count() == 1
    assert spy.at(0, 0) == "reason"
