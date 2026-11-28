# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

import sys
from typing import NamedTuple

import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent

from mpvqc.player.services import key_command

Modifiers = Qt.KeyboardModifier
Keys = Qt.Key


class KeyCommandCase(NamedTuple):
    expected: str | None
    key: Keys | None
    modifiers: Modifiers


@pytest.mark.parametrize(
    ("expected", "key", "modifiers"),
    [
        KeyCommandCase(
            expected=None,
            key=None,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected=None,
            key=None,
            modifiers=Modifiers.ShiftModifier,
        ),
        KeyCommandCase(
            expected=None,
            key=None,
            modifiers=Modifiers.AltModifier,
        ),
        KeyCommandCase(
            expected=None,
            key=None,
            modifiers=Modifiers.ControlModifier,
        ),
        KeyCommandCase(
            expected=None,
            key=None,
            modifiers=Modifiers.AltModifier | Modifiers.ControlModifier | Modifiers.ShiftModifier,
        ),
        KeyCommandCase(
            expected="PGUP",
            key=Keys.Key_PageUp,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="HOME",
            key=Keys.Key_Home,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="LEFT",
            key=Keys.Key_Left,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="RIGHT",
            key=Keys.Key_Right,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="SPACE",
            key=Keys.Key_Space,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="shift+SPACE",
            key=Keys.Key_Space,
            modifiers=Modifiers.ShiftModifier,
        ),
        KeyCommandCase(
            expected="ctrl+SPACE",
            key=Keys.Key_Space,
            modifiers=Modifiers.ControlModifier,
        ),
        KeyCommandCase(
            expected="alt+SPACE",
            key=Keys.Key_Space,
            modifiers=Modifiers.AltModifier,
        ),
        KeyCommandCase(
            expected="shift+alt+SPACE",
            key=Keys.Key_Space,
            modifiers=Modifiers.AltModifier | Modifiers.ShiftModifier,
        ),
        KeyCommandCase(
            expected="shift+LEFT",
            key=Keys.Key_Left,
            modifiers=Modifiers.ShiftModifier,
        ),
        KeyCommandCase(
            expected="shift+RIGHT",
            key=Keys.Key_Right,
            modifiers=Modifiers.ShiftModifier,
        ),
        KeyCommandCase(
            expected="ctrl+LEFT",
            key=Keys.Key_Left,
            modifiers=Modifiers.ControlModifier,
        ),
        KeyCommandCase(
            expected="ctrl+RIGHT",
            key=Keys.Key_Right,
            modifiers=Modifiers.ControlModifier,
        ),
        KeyCommandCase(
            expected="UP",
            key=Keys.Key_Up,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="shift+UP",
            key=Keys.Key_Up,
            modifiers=Modifiers.ShiftModifier,
        ),
        KeyCommandCase(
            expected="DOWN",
            key=Keys.Key_Down,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="ctrl+DOWN",
            key=Keys.Key_Down,
            modifiers=Modifiers.ControlModifier,
        ),
        KeyCommandCase(
            expected="BS",
            key=Keys.Key_Backspace,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="alt+BS",
            key=Keys.Key_Backspace,
            modifiers=Modifiers.AltModifier,
        ),
        KeyCommandCase(
            expected="ENTER",
            key=Keys.Key_Return,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="ctrl+ENTER",
            key=Keys.Key_Return,
            modifiers=Modifiers.ControlModifier,
        ),
        KeyCommandCase(
            expected="ENTER",
            key=Keys.Key_Enter,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected=None,
            key=Keys.Key_F1,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected=None,
            key=Keys.Key_F1,
            modifiers=Modifiers.ControlModifier,
        ),
        KeyCommandCase(
            expected="u",
            key=Keys.Key_U,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="U",
            key=Keys.Key_U,
            modifiers=Modifiers.ShiftModifier,
        ),
        KeyCommandCase(
            expected="alt+u",
            key=Keys.Key_U,
            modifiers=Modifiers.AltModifier,
        ),
        KeyCommandCase(
            expected="alt+U",
            key=Keys.Key_U,
            modifiers=Modifiers.AltModifier | Modifiers.ShiftModifier,
        ),
        KeyCommandCase(
            expected="ctrl+u",
            key=Keys.Key_U,
            modifiers=Modifiers.ControlModifier,
        ),
        KeyCommandCase(
            expected="ctrl+U",
            key=Keys.Key_U,
            modifiers=Modifiers.ControlModifier | Modifiers.ShiftModifier,
        ),
        KeyCommandCase(
            expected="ctrl+alt+u",
            key=Keys.Key_U,
            modifiers=Modifiers.ControlModifier | Modifiers.AltModifier,
        ),
        KeyCommandCase(
            expected="ctrl+alt+U",
            key=Keys.Key_U,
            modifiers=Modifiers.AltModifier | Modifiers.ControlModifier | Modifiers.ShiftModifier,
        ),
        KeyCommandCase(
            expected="0",
            key=Keys.Key_0,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="ctrl+alt+0",
            key=Keys.Key_0,
            modifiers=Modifiers.AltModifier | Modifiers.ControlModifier | Modifiers.ShiftModifier,
        ),
        KeyCommandCase(
            expected="p",
            key=Keys.Key_P,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected=".",
            key=Keys.Key_Period,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected=",",
            key=Keys.Key_Comma,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="9",
            key=Keys.Key_9,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="m",
            key=Keys.Key_M,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="j",
            key=Keys.Key_J,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="J",
            key=Keys.Key_J,
            modifiers=Modifiers.ShiftModifier,
        ),
        KeyCommandCase(
            expected="ä",
            key=Keys.Key_Adiaeresis,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="Ä",
            key=Keys.Key_Adiaeresis,
            modifiers=Modifiers.ShiftModifier,
        ),
        KeyCommandCase(
            expected="å",
            key=Keys.Key_Aring,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="Å",
            key=Keys.Key_Aring,
            modifiers=Modifiers.ShiftModifier,
        ),
        KeyCommandCase(
            expected="ø",
            key=Keys.Key_Ooblique,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="ctrl+ø",
            key=Keys.Key_Ooblique,
            modifiers=Modifiers.ControlModifier,
        ),
        KeyCommandCase(
            expected="ß",
            key=Keys.Key_ssharp,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="ß",
            key=Keys.Key_ssharp,
            modifiers=Modifiers.ShiftModifier,
        ),
        KeyCommandCase(
            expected="SHARP",
            key=Keys.Key_NumberSign,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="SHARP",
            key=Keys.Key_NumberSign,
            modifiers=Modifiers.ShiftModifier,
        ),
        KeyCommandCase(
            expected="l",
            key=Keys.Key_L,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="s",
            key=Keys.Key_S,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="S",
            key=Keys.Key_S,
            modifiers=Modifiers.ShiftModifier,
        ),
        KeyCommandCase(
            expected="b",
            key=Keys.Key_B,
            modifiers=Modifiers.NoModifier,
        ),
        KeyCommandCase(
            expected="i",
            key=Keys.Key_I,
            modifiers=Modifiers.NoModifier,
        ),
    ],
)
def test_key_command(expected: str | None, key: Keys | None, modifiers: Modifiers) -> None:
    event = QKeyEvent(QEvent.Type.KeyPress, key.value if key else 0, modifiers)
    assert key_command(Keys(event.key()), event.modifiers()) == expected


CTRL_ALT = Modifiers.ControlModifier | Modifiers.AltModifier


class PlatformKeyCommandCase(NamedTuple):
    platform: str
    expected: str
    key: Keys
    modifiers: Modifiers


@pytest.mark.parametrize(
    "case",
    [
        PlatformKeyCommandCase(platform="win32", expected="ctrl+alt+0", key=Keys.Key_0, modifiers=CTRL_ALT),
        PlatformKeyCommandCase(platform="win32", expected="@", key=Keys.Key_At, modifiers=CTRL_ALT),
        PlatformKeyCommandCase(platform="linux", expected="ctrl+alt+0", key=Keys.Key_0, modifiers=CTRL_ALT),
        PlatformKeyCommandCase(platform="linux", expected="ctrl+alt+@", key=Keys.Key_At, modifiers=CTRL_ALT),
    ],
    ids=lambda case: f"{case.platform} {case.expected}",
)
def test_key_command_on_platform(monkeypatch: pytest.MonkeyPatch, case: PlatformKeyCommandCase) -> None:
    monkeypatch.setattr(sys, "platform", case.platform)

    assert key_command(case.key, case.modifiers) == case.expected
