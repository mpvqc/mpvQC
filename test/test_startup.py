# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

import logging
import time

from mpvqc.startup import log_startup_time

_STARTED_SECONDS_AGO = 3600
_STARTED_MS_AGO = 3_600_000
_SLACK_MS = 1000


def test_startup_time_logged_at_info(caplog):
    with caplog.at_level(logging.INFO):
        log_startup_time(time.perf_counter() - _STARTED_SECONDS_AGO)

    [record] = [r for r in caplog.records if "Startup took" in r.getMessage()]
    assert record.levelno == logging.INFO
    [elapsed_ms] = record.args
    assert _STARTED_MS_AGO - _SLACK_MS < elapsed_ms < _STARTED_MS_AGO + _SLACK_MS
