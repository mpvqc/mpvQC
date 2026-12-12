# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

import errno
import os
import secrets
import shutil
from contextlib import contextmanager
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path


def write(file: Path, content: str) -> None:
    with replacing(file) as temporary:
        temporary.write_text(content, encoding="utf-8", newline="\n")


@contextmanager
def replacing(target: Path) -> Generator[Path]:
    target = target.resolve()
    if target.exists() and not os.access(target, os.W_OK):
        raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), str(target))

    temporary = target.with_name(f".{target.name}.{secrets.token_hex(4)}.tmp")
    try:
        yield temporary
        _move(temporary, onto=target)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


def _move(temporary: Path, *, onto: Path) -> None:
    with temporary.open("rb+") as file:
        os.fsync(file.fileno())
    if onto.exists():
        shutil.copymode(onto, temporary)
    temporary.replace(onto)
