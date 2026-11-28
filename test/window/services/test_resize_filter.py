# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

from typing import TYPE_CHECKING, NamedTuple

import pytest
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent

from mpvqc.window.services.linux import (
    WindowResizeFilter,
    cursor_shape_for,
    resize_edges_at,
)

if TYPE_CHECKING:
    from test.window.services.conftest import RecordingWindow

WINDOW_X = 100
WINDOW_Y = 50
WIDTH = 800
HEIGHT = 600
DROP_SHADOW_MARGIN = 20

NO_EDGES = Qt.Edge(0)

LEFT_BAND = (15, 300)
TOP_LEFT_BAND = (15, 15)
INTERIOR = (400, 300)


class EdgeCase(NamedTuple):
    name: str
    x: int
    y: int
    expected: Qt.Edge


EDGE_CASES = [
    EdgeCase(name="interior center", x=400, y=300, expected=NO_EDGES),
    EdgeCase(name="interior boundary just inside content", x=DROP_SHADOW_MARGIN, y=300, expected=NO_EDGES),
    EdgeCase(name="deep shadow outside the band", x=5, y=5, expected=NO_EDGES),
    EdgeCase(name="left band outer boundary", x=12, y=300, expected=Qt.Edge.LeftEdge),
    EdgeCase(name="left band inner boundary", x=19, y=300, expected=Qt.Edge.LeftEdge),
    EdgeCase(name="just outside left band", x=11, y=300, expected=NO_EDGES),
    EdgeCase(name="right band outer boundary", x=780, y=300, expected=Qt.Edge.RightEdge),
    EdgeCase(name="right band inner boundary", x=787, y=300, expected=Qt.Edge.RightEdge),
    EdgeCase(name="just outside right band", x=788, y=300, expected=NO_EDGES),
    EdgeCase(name="top band", x=400, y=12, expected=Qt.Edge.TopEdge),
    EdgeCase(name="bottom band", x=400, y=580, expected=Qt.Edge.BottomEdge),
    EdgeCase(name="just outside bottom band", x=400, y=588, expected=NO_EDGES),
    EdgeCase(name="top left corner", x=12, y=12, expected=Qt.Edge.TopEdge | Qt.Edge.LeftEdge),
    EdgeCase(name="top right corner", x=787, y=12, expected=Qt.Edge.TopEdge | Qt.Edge.RightEdge),
    EdgeCase(name="bottom left corner", x=12, y=587, expected=Qt.Edge.BottomEdge | Qt.Edge.LeftEdge),
    EdgeCase(name="bottom right corner", x=787, y=587, expected=Qt.Edge.BottomEdge | Qt.Edge.RightEdge),
]


@pytest.mark.parametrize("case", EDGE_CASES, ids=lambda case: case.name)
def test_resize_edges(case: EdgeCase) -> None:
    assert resize_edges_at(case.x, case.y, WIDTH, HEIGHT, DROP_SHADOW_MARGIN) == case.expected


class CursorCase(NamedTuple):
    name: str
    edges: Qt.Edge
    expected: Qt.CursorShape | None


CURSOR_CASES = [
    CursorCase(
        name="top left",
        edges=Qt.Edge.TopEdge | Qt.Edge.LeftEdge,
        expected=Qt.CursorShape.SizeFDiagCursor,
    ),
    CursorCase(
        name="bottom right",
        edges=Qt.Edge.BottomEdge | Qt.Edge.RightEdge,
        expected=Qt.CursorShape.SizeFDiagCursor,
    ),
    CursorCase(
        name="top right",
        edges=Qt.Edge.TopEdge | Qt.Edge.RightEdge,
        expected=Qt.CursorShape.SizeBDiagCursor,
    ),
    CursorCase(
        name="bottom left",
        edges=Qt.Edge.BottomEdge | Qt.Edge.LeftEdge,
        expected=Qt.CursorShape.SizeBDiagCursor,
    ),
    CursorCase(
        name="top",
        edges=Qt.Edge.TopEdge,
        expected=Qt.CursorShape.SizeVerCursor,
    ),
    CursorCase(
        name="bottom",
        edges=Qt.Edge.BottomEdge,
        expected=Qt.CursorShape.SizeVerCursor,
    ),
    CursorCase(
        name="left",
        edges=Qt.Edge.LeftEdge,
        expected=Qt.CursorShape.SizeHorCursor,
    ),
    CursorCase(
        name="right",
        edges=Qt.Edge.RightEdge,
        expected=Qt.CursorShape.SizeHorCursor,
    ),
    CursorCase(
        name="no edges",
        edges=NO_EDGES,
        expected=None,
    ),
]


@pytest.mark.parametrize("case", CURSOR_CASES, ids=lambda case: case.name)
def test_cursor_shape(case: CursorCase) -> None:
    assert cursor_shape_for(case.edges) == case.expected


@pytest.fixture
def restore_cursor(qt_app):
    yield
    while qt_app.overrideCursor() is not None:
        qt_app.restoreOverrideCursor()


@pytest.fixture
def window(make_recording_window) -> RecordingWindow:
    window = make_recording_window()
    window.setPosition(WINDOW_X, WINDOW_Y)
    window.resize(WIDTH, HEIGHT)
    return window


@pytest.fixture
def resize_filter(window, qt_app, restore_cursor) -> WindowResizeFilter:
    event_filter = WindowResizeFilter(window, qt_app)
    event_filter.set_drop_shadow_margin(DROP_SHADOW_MARGIN)
    return event_filter


def make_mouse_event(event_type: QEvent.Type, x: int, y: int) -> QMouseEvent:
    # x and y are window coordinates; the filter reads the global position.
    pos = QPointF(x, y)
    global_pos = QPointF(WINDOW_X + x, WINDOW_Y + y)
    button = Qt.MouseButton.LeftButton if event_type == QEvent.Type.MouseButtonPress else Qt.MouseButton.NoButton
    return QMouseEvent(event_type, pos, pos, global_pos, button, button, Qt.KeyboardModifier.NoModifier)


def move_to(event_filter: WindowResizeFilter, window: RecordingWindow, point: tuple[int, int]) -> bool:
    return event_filter.eventFilter(window, make_mouse_event(QEvent.Type.MouseMove, *point))


def press_at(event_filter: WindowResizeFilter, window: RecordingWindow, point: tuple[int, int]) -> bool:
    return event_filter.eventFilter(window, make_mouse_event(QEvent.Type.MouseButtonPress, *point))


def test_move_over_band_sets_resize_cursor(qt_app, resize_filter, window):
    handled = move_to(resize_filter, window, LEFT_BAND)

    assert handled is False
    override = qt_app.overrideCursor()
    assert override is not None
    assert override.shape() == Qt.CursorShape.SizeHorCursor


def test_move_back_to_interior_restores_cursor(qt_app, resize_filter, window):
    move_to(resize_filter, window, LEFT_BAND)
    move_to(resize_filter, window, INTERIOR)

    assert qt_app.overrideCursor() is None


def test_restored_cursor_is_not_restored_twice(qt_app, resize_filter, window):
    move_to(resize_filter, window, LEFT_BAND)
    move_to(resize_filter, window, INTERIOR)
    qt_app.setOverrideCursor(Qt.CursorShape.WaitCursor)

    move_to(resize_filter, window, INTERIOR)

    # The override now on the stack belongs to someone else.
    override = qt_app.overrideCursor()
    assert override is not None
    assert override.shape() == Qt.CursorShape.WaitCursor


def test_press_in_band_starts_system_resize(resize_filter, window):
    handled = press_at(resize_filter, window, TOP_LEFT_BAND)

    assert handled is True
    assert window.system_resizes == [Qt.Edge.TopEdge | Qt.Edge.LeftEdge]


def test_press_in_interior_is_ignored(qt_app, resize_filter, window):
    move_to(resize_filter, window, LEFT_BAND)

    handled = press_at(resize_filter, window, INTERIOR)

    assert handled is False
    assert window.system_resizes == []
    assert qt_app.overrideCursor() is None


def test_window_state_change_restores_cursor(qt_app, resize_filter, window):
    move_to(resize_filter, window, LEFT_BAND)

    window.setWindowState(Qt.WindowState.WindowMaximized)

    assert qt_app.overrideCursor() is None


def test_non_normal_window_state_disables_resize(qt_app, resize_filter, window):
    move_to(resize_filter, window, LEFT_BAND)
    # The state without its signal, so the filter has to clear the cursor itself.
    window.blockSignals(True)
    window.setWindowState(Qt.WindowState.WindowMaximized)
    window.blockSignals(False)

    handled = move_to(resize_filter, window, LEFT_BAND)

    assert handled is False
    assert qt_app.overrideCursor() is None


def test_without_margin_nothing_happens(qt_app, window, restore_cursor):
    event_filter = WindowResizeFilter(window, qt_app)

    # Just past the right edge, where the band of a zero margin would sit.
    handled = move_to(event_filter, window, (WIDTH, 300))

    assert handled is False
    assert qt_app.overrideCursor() is None


def test_dropped_margin_restores_cursor(qt_app, resize_filter, window):
    move_to(resize_filter, window, LEFT_BAND)
    resize_filter.set_drop_shadow_margin(0)

    handled = move_to(resize_filter, window, LEFT_BAND)

    assert handled is False
    assert qt_app.overrideCursor() is None
