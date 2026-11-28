# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

import logging
import re
import sys
from typing import NamedTuple

import pytest
from PySide6.QtCore import QLoggingCategory

from mpvqc.logging_utils import (
    MpvqcFormatter,
    attach_file_logging,
    logger_name_from,
    mute_noisy_qt_categories,
    use_color,
)


class UseColorTestCase(NamedTuple):
    env_var: str | None
    is_tty: bool
    expected: bool


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)


@pytest.mark.parametrize(
    "test_case",
    [
        UseColorTestCase(env_var="1", is_tty=True, expected=False),
        UseColorTestCase(env_var="yes", is_tty=True, expected=False),
        UseColorTestCase(env_var="", is_tty=True, expected=True),
        UseColorTestCase(env_var=None, is_tty=True, expected=True),
        UseColorTestCase(env_var=None, is_tty=False, expected=False),
        UseColorTestCase(env_var="", is_tty=False, expected=False),
    ],
)
def test_use_color(monkeypatch, test_case: UseColorTestCase):
    if test_case.env_var is not None:
        monkeypatch.setenv("NO_COLOR", test_case.env_var)
    monkeypatch.setattr("sys.stdout.isatty", lambda: test_case.is_tty)
    assert use_color() == test_case.expected


class LoggerNameCase(NamedTuple):
    name: str
    raw: str
    expected: str


@pytest.mark.parametrize(
    "case",
    [
        LoggerNameCase(
            name="qrc root file",
            raw="qrc:/qt/qml/MpvqcApplication.qml",
            expected="MpvqcApplication",
        ),
        LoggerNameCase(
            name="trailing qml chars kept",
            raw="qrc:/qt/qml/MpvqcOverlayPanel.qml",
            expected="MpvqcOverlayPanel",
        ),
        LoggerNameCase(
            name="nested module path",
            raw="qrc:/qt/qml/io/github/mpvqc/mpvQC/Views/Player/MpvqcPlayerView.qml",
            expected="io.github.mpvqc.mpvQC.Views.Player.MpvqcPlayerView",
        ),
    ],
    ids=lambda case: case.name,
)
def test_logger_name_from(case: LoggerNameCase):
    assert logger_name_from(case.raw) == case.expected


@pytest.fixture
def info_record() -> logging.LogRecord:
    return logging.LogRecord("mpvqc", logging.INFO, "path", 1, "the message", None, None)


def test_colored_formatter_emits_ansi_escapes(info_record):
    formatter = MpvqcFormatter(colored=True)

    assert "\033[" in formatter.format(info_record)


def test_plain_formatter_writes_the_bare_line(info_record):
    formatter = MpvqcFormatter(colored=False)
    timestamp = formatter.formatTime(info_record)

    assert formatter.format(info_record) == f"{timestamp} | INFO     | mpvqc:1 | the message"


def test_formatter_appends_exception_traceback():
    formatter = MpvqcFormatter(colored=False)
    try:
        msg = "boom"
        raise ValueError(msg)
    except ValueError:
        record = logging.LogRecord("mpvqc", logging.ERROR, "path", 1, "the message", None, sys.exc_info())

    formatted = formatter.format(record)

    assert "the message" in formatted
    assert "Traceback" in formatted
    assert "ValueError: boom" in formatted


@pytest.fixture
def isolated_root_logger():
    root = logging.getLogger()
    saved_handlers = root.handlers[:]
    saved_level = root.level
    root.handlers = []
    root.setLevel(logging.DEBUG)
    yield root
    for handler in root.handlers:
        handler.close()
    root.handlers = saved_handlers
    root.setLevel(saved_level)


def test_attach_file_logging_writes_plain_records(tmp_path, isolated_root_logger):
    log_file = tmp_path / "mpvQC.log"

    attach_file_logging(log_file)
    logging.getLogger("mpvqc.filetest").info("hello-from-file-test")
    for handler in isolated_root_logger.handlers:
        handler.flush()

    content = log_file.read_text(encoding="utf-8")
    assert re.fullmatch(r"[\d-]+ [\d:,]+ \| INFO     \| mpvqc\.filetest:\d+ \| hello-from-file-test\n", content)


@pytest.fixture
def default_qt_filter_rules():
    QLoggingCategory.setFilterRules("")
    yield
    QLoggingCategory.setFilterRules("")


@pytest.mark.usefixtures("default_qt_filter_rules")
def test_mute_noisy_qt_categories_mutes_wayland_text_input_warnings():
    # pyrefly: ignore [bad-argument-type]
    text_input = QLoggingCategory("qt.qpa.wayland.textinput")
    # pyrefly: ignore [bad-argument-type]
    other = QLoggingCategory("qt.qpa.wayland")
    assert text_input.isWarningEnabled()

    mute_noisy_qt_categories()

    assert not text_input.isWarningEnabled()
    assert text_input.isCriticalEnabled()
    assert other.isWarningEnabled()
