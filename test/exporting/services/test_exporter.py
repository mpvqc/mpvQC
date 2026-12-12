# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

import errno
import json
import stat
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple
from unittest.mock import MagicMock

import pytest
from PySide6.QtCore import QStandardPaths

from mpvqc.exporting.services import ExportService
from mpvqc.shared import Comment

if TYPE_CHECKING:
    from collections.abc import Callable

    from PySide6.QtCore import SignalInstance


@pytest.fixture
def service(qt_app, manual_executor) -> ExportService:
    return ExportService(manual_executor)


@pytest.fixture
def configure_mocks(qt_app, comments_service_mock, export_settings_service, player_service_mock):
    def _make_mock(
        video: Path | str | None = None,
        nickname: str | None = None,
        comments: list | None = None,
        subtitles: list | None = None,
        write_header_date: bool = False,
        write_header_generator: bool = False,
        write_header_nickname: bool = False,
        write_header_video_path: bool = False,
        write_header_subtitles: bool = False,
    ):
        comments_service_mock.comments.return_value = tuple(comments or ())

        export_settings_service.nickname = nickname
        export_settings_service.write_header_date = write_header_date
        export_settings_service.write_header_generator = write_header_generator
        export_settings_service.write_header_nickname = write_header_nickname
        export_settings_service.write_header_video_path = write_header_video_path
        export_settings_service.write_header_subtitles = write_header_subtitles

        player_service_mock.path = str(video) if video else None
        player_service_mock.external_subtitles = tuple(str(s) for s in subtitles or ())

    return _make_mock


HOME = Path.home()
MOVIES = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.MoviesLocation))


def test_proposal_sits_beside_the_video(configure_mocks, service):
    configure_mocks(video=HOME / "Documents" / "my-movie.mp4", nickname="some-nickname")

    actual = service.generate_file_path_proposal("json")

    assert actual == HOME / "Documents" / "[QC]_my-movie_some-nickname.json"


def test_proposal_falls_back_to_the_movies_directory(configure_mocks, service):
    configure_mocks(video=None, nickname=None)

    actual = service.generate_file_path_proposal("txt")

    assert actual == MOVIES / "[QC]_untitled.txt"


def test_save_writes_v1_document(configure_mocks, service, tmp_path, make_spy, wait_for_jobs):
    configure_mocks()
    error_spy = make_spy(service.save_failed)
    file = tmp_path / "saved.json"

    service.save(file)
    wait_for_jobs()

    assert json.loads(file.read_text(encoding="utf-8"))["version"] == 1
    assert error_spy.count() == 0


def test_save_signals_on_write_failure(configure_mocks, service, tmp_path, make_spy, wait_for_jobs):
    configure_mocks()
    error_spy = make_spy(service.save_failed)
    file = tmp_path / "missing-directory" / "document"

    service.save(file)
    wait_for_jobs()

    assert error_spy.count() == 1


def test_save_signals_the_reason_the_system_gives(
    configure_mocks, service, tmp_path, monkeypatch, make_spy, wait_for_jobs
):
    configure_mocks()
    error_spy = make_spy(service.save_failed)

    def fail(*_args: object, **_kwargs: object) -> int:
        raise OSError(errno.ENOSPC, "disk full")

    monkeypatch.setattr(Path, "write_text", fail)

    service.save(tmp_path / "saved.json")
    wait_for_jobs()

    assert error_spy.count() == 1
    assert error_spy.at(invocation=0, argument=0) == "disk full"


def test_failed_save_keeps_the_previous_document(configure_mocks, service, tmp_path, monkeypatch, wait_for_jobs):
    configure_mocks()
    file = tmp_path / "saved.json"
    file.write_bytes(b"previous")

    def fail_midway(self: Path, *_args: object, **_kwargs: object) -> int:
        self.write_bytes(b"partial")
        raise OSError(errno.ENOSPC, "disk full")

    monkeypatch.setattr(Path, "write_text", fail_midway)

    service.save(file)
    wait_for_jobs()

    assert file.read_bytes() == b"previous"
    assert list(tmp_path.iterdir()) == [file]


def test_save_refuses_a_read_only_document(configure_mocks, service, tmp_path, make_spy, wait_for_jobs):
    configure_mocks()
    error_spy = make_spy(service.save_failed)
    file = tmp_path / "saved.json"
    file.write_bytes(b"previous")
    file.chmod(stat.S_IREAD)

    service.save(file)
    wait_for_jobs()

    assert error_spy.count() == 1
    assert file.read_bytes() == b"previous"
    assert list(tmp_path.iterdir()) == [file]


def test_save_records_save(configure_mocks, service, tmp_path, session_service_mock, wait_for_jobs):
    configure_mocks()
    file = tmp_path / "saved.txt"

    service.save(file)
    wait_for_jobs()

    session_service_mock.record_save.assert_called_once_with(file)


def test_save_failure_does_not_record_save(configure_mocks, service, tmp_path, session_service_mock, wait_for_jobs):
    configure_mocks()
    file = tmp_path / "missing-directory" / "document"

    service.save(file)
    wait_for_jobs()

    session_service_mock.record_save.assert_not_called()


def test_export_classic_writes_classic_document_without_recording(
    configure_mocks, service, tmp_path, session_service_mock, wait_for_jobs
):
    configure_mocks()
    file = tmp_path / "export.txt"

    service.export_classic(file)
    wait_for_jobs()

    assert file.read_text(encoding="utf-8").startswith("[FILE]")
    session_service_mock.record_save.assert_not_called()


def test_export_classic_signals_on_write_failure(configure_mocks, service, tmp_path, make_spy, wait_for_jobs):
    configure_mocks()
    error_spy = make_spy(service.export_failed)
    file = tmp_path / "missing-directory" / "document"

    service.export_classic(file)
    wait_for_jobs()

    assert error_spy.count() == 1


def test_export_custom_succeeds(configure_mocks, service, tmp_path, make_spy, wait_for_jobs):
    configure_mocks(nickname="lorem")
    error_spy = make_spy(service.export_template_failed)
    template = tmp_path / "template.jinja"
    template.write_text("nick: {{ nickname }}", encoding="utf-8")
    file = tmp_path / "export.txt"

    service.export_custom(file, template)
    wait_for_jobs()

    assert error_spy.count() == 0
    assert file.read_text(encoding="utf-8") == "nick: lorem"


def test_document_is_written_as_utf8_with_unix_line_endings(configure_mocks, service, tmp_path, wait_for_jobs):
    configure_mocks()
    template = tmp_path / "template.jinja"
    template.write_bytes("ä\nö".encode())
    file = tmp_path / "export.txt"

    service.export_custom(file, template)
    wait_for_jobs()

    assert file.read_bytes() == "ä\nö".encode()


@pytest.mark.parametrize(
    ("template_content", "expected_lineno"),
    [
        ("{% if %}", 1),
        ("{{ undefined_thing() }}", -1),
    ],
)
def test_export_custom_signals_on_render_failure(
    configure_mocks, service, tmp_path, make_spy, template_content, expected_lineno, wait_for_jobs
):
    configure_mocks()
    error_spy = make_spy(service.export_template_failed)
    template = tmp_path / "template.jinja"
    template.write_text(template_content, encoding="utf-8")

    service.export_custom(tmp_path / "export.txt", template)
    wait_for_jobs()

    assert error_spy.count() == 1
    assert error_spy.at(invocation=0, argument=0)
    assert error_spy.at(invocation=0, argument=1) == expected_lineno


@pytest.mark.parametrize(
    "template_content",
    [
        "{{ ''.__class__.__mro__[1].__subclasses__() }}",
        "{{ cycler.__init__.__globals__ }}",
        "{{ comments.append(1) }}",
    ],
)
def test_export_custom_blocks_unsafe_templates(
    configure_mocks, service, tmp_path, make_spy, template_content, wait_for_jobs
):
    configure_mocks()
    error_spy = make_spy(service.export_template_failed)
    file = tmp_path / "export.txt"
    template = tmp_path / "template.jinja"
    template.write_text(template_content, encoding="utf-8")

    service.export_custom(file, template)
    wait_for_jobs()

    assert error_spy.count() == 1
    assert not file.exists()


@pytest.mark.parametrize(
    "read_error",
    [
        UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid"),
        FileNotFoundError("template gone"),
    ],
)
def test_export_custom_signals_on_template_read_failure(configure_mocks, service, make_spy, read_error, wait_for_jobs):
    configure_mocks()
    error_spy = make_spy(service.export_template_failed)
    template_mock = MagicMock()
    template_mock.read_text.side_effect = read_error

    service.export_custom(MagicMock(), template_mock)
    wait_for_jobs()

    assert error_spy.count() == 1
    assert error_spy.at(invocation=0, argument=1) == -1


def test_export_custom_signals_on_write_failure(configure_mocks, service, tmp_path, make_spy, wait_for_jobs):
    configure_mocks()
    error_spy = make_spy(service.export_failed)
    template = tmp_path / "template.jinja"
    template.write_text("static", encoding="utf-8")
    file = tmp_path / "missing-directory" / "document"

    service.export_custom(file, template)
    wait_for_jobs()

    assert error_spy.count() == 1


def test_backup_writes_archive(configure_mocks, service, application_paths_service_mock, tmp_path, wait_for_jobs):
    application_paths_service_mock.dir_backup = tmp_path
    configure_mocks(comments=[Comment(time=50 * 1000, comment_type="Spelling", comment="My comment")])

    service.backup()
    wait_for_jobs()

    assert len(list(tmp_path.glob("*.zip"))) == 1


def test_backup_failure_is_logged_and_signaled(
    configure_mocks, service, application_paths_service_mock, tmp_path, make_spy, caplog, wait_for_jobs
):
    application_paths_service_mock.dir_backup = tmp_path / "does-not-exist"
    configure_mocks()
    error_spy = make_spy(service.backup_failed)

    service.backup()
    wait_for_jobs()

    [record] = [record for record in caplog.records if record.getMessage() == "Failed to create backup"]
    assert record.exc_info is not None
    assert isinstance(record.exc_info[1], OSError)
    assert error_spy.count() == 1
    assert error_spy.at(invocation=0, argument=0) == record.exc_info[1].strerror
    assert not (tmp_path / "does-not-exist").exists()


LONE_SURROGATE = "\ud800"


def _make_comment_template(tmp_path: Path) -> Path:
    template = tmp_path / "template.jinja"
    template.write_text("{{ comments[0].comment }}", encoding="utf-8")
    return template


class UnencodableCommentCase(NamedTuple):
    name: str
    log_message: str
    failed: Callable[[ExportService], SignalInstance]
    invoke: Callable[[ExportService, Path, Path], None]


UNENCODABLE_COMMENT_CASES = [
    UnencodableCommentCase(
        name="save",
        log_message="Failed to save document",
        failed=lambda service: service.save_failed,
        invoke=lambda service, document, template: service.save(document),
    ),
    UnencodableCommentCase(
        name="export_classic",
        log_message="Failed to export document",
        failed=lambda service: service.export_failed,
        invoke=lambda service, document, template: service.export_classic(document),
    ),
    UnencodableCommentCase(
        name="export_custom",
        log_message="Failed to export document",
        failed=lambda service: service.export_failed,
        invoke=lambda service, document, template: service.export_custom(document, template),
    ),
]


@pytest.mark.parametrize("case", UNENCODABLE_COMMENT_CASES, ids=lambda case: case.name)
def test_unexpected_error_signals_the_failed_operation_with_the_error(
    case, configure_mocks, service, tmp_path, make_spy, wait_for_jobs
):
    configure_mocks(comments=[Comment(time=0, comment_type="Spelling", comment=LONE_SURROGATE)])
    failed_spy = make_spy(case.failed(service))
    template_spy = make_spy(service.export_template_failed)

    case.invoke(service, tmp_path / "document", _make_comment_template(tmp_path))
    wait_for_jobs()

    assert failed_spy.count() == 1
    assert failed_spy.at(invocation=0, argument=0).startswith("UnicodeEncodeError: ")
    assert template_spy.count() == 0


@pytest.mark.parametrize("case", UNENCODABLE_COMMENT_CASES, ids=lambda case: case.name)
def test_unexpected_error_is_logged_with_its_traceback(
    case,
    configure_mocks,
    service,
    tmp_path,
    caplog,
    wait_for_jobs,
):
    configure_mocks(comments=[Comment(time=0, comment_type="Spelling", comment=LONE_SURROGATE)])
    document = tmp_path / "document"

    case.invoke(service, document, _make_comment_template(tmp_path))
    wait_for_jobs()

    [record] = [record for record in caplog.records if record.getMessage() == f"{case.log_message} to {document}"]
    assert record.exc_info is not None
    assert isinstance(record.exc_info[1], UnicodeEncodeError)


def test_unexpected_save_error_does_not_record_save(
    configure_mocks, service, tmp_path, session_service_mock, wait_for_jobs
):
    configure_mocks(comments=[Comment(time=0, comment_type="Spelling", comment=LONE_SURROGATE)])

    service.save(tmp_path / "document")
    wait_for_jobs()

    session_service_mock.record_save.assert_not_called()
