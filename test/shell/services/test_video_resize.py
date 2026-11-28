# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: GPL-3.0-or-later

from typing import TYPE_CHECKING, NamedTuple
from unittest.mock import MagicMock

import pytest
from PySide6.QtCore import Qt

from mpvqc.player.services import PlayerService
from mpvqc.shell.services import (
    ResizeResult,
    ShellSettingsService,
    VideoResizeService,
    ViewDimensions,
    calculate_horizontal_layout_sizes,
    calculate_vertical_layout_sizes,
)
from mpvqc.window.services import (
    MainWindowService,
    PlatformCapabilities,
    PlatformService,
    linux_desktop_capabilities,
    linux_tiling_capabilities,
)

if TYPE_CHECKING:
    import inject

HEADER_HEIGHT = 40
HANDLE_WIDTH = 6
HANDLE_HEIGHT = 6


class VerticalLayoutTestCase(NamedTuple):
    video_width: int
    video_height: int
    table_height: int
    available_height: int
    expected: ResizeResult


@pytest.mark.parametrize(
    "case",
    [
        VerticalLayoutTestCase(
            video_width=854,
            video_height=480,
            table_height=200,
            available_height=int(1440 * 0.95),
            expected=ResizeResult(
                window_width=854,
                window_height=726,
                table_width=854,
                table_height=200,
            ),
        ),
        VerticalLayoutTestCase(
            video_width=854,
            video_height=480,
            table_height=900,
            available_height=int(1440 * 0.95),
            expected=ResizeResult(
                window_width=854,
                window_height=1368,
                table_width=854,
                table_height=842,
            ),
        ),
        VerticalLayoutTestCase(
            video_width=854,
            video_height=480,
            table_height=200,
            available_height=526,
            expected=ResizeResult(
                window_width=854,
                window_height=526,
                table_width=854,
                table_height=0,
            ),
        ),
    ],
)
def test_calculate_vertical_layout_sizes(case: VerticalLayoutTestCase):
    actual = calculate_vertical_layout_sizes(
        video_width=case.video_width,
        video_height=case.video_height,
        header_height=HEADER_HEIGHT,
        handle_height=HANDLE_HEIGHT,
        table_height=case.table_height,
        available_height=case.available_height,
    )
    assert actual == case.expected


class HorizontalLayoutTestCase(NamedTuple):
    video_width: int
    video_height: int
    table_width: int
    available_width: int
    expected: ResizeResult


@pytest.mark.parametrize(
    "case",
    [
        HorizontalLayoutTestCase(
            video_width=854,
            video_height=480,
            table_width=300,
            available_width=int(2560 * 0.95),
            expected=ResizeResult(
                window_width=1160,
                window_height=520,
                table_width=300,
                table_height=480,
            ),
        ),
        HorizontalLayoutTestCase(
            video_width=854,
            video_height=480,
            table_width=5000,
            available_width=int(2560 * 0.95),
            expected=ResizeResult(
                window_width=2432,
                window_height=520,
                table_width=1572,
                table_height=480,
            ),
        ),
        HorizontalLayoutTestCase(
            video_width=796,
            video_height=480,
            table_width=300,
            available_width=802,
            expected=ResizeResult(
                window_width=802,
                window_height=520,
                table_width=0,
                table_height=480,
            ),
        ),
    ],
)
def test_calculate_horizontal_layout_sizes(case: HorizontalLayoutTestCase):
    actual = calculate_horizontal_layout_sizes(
        video_width=case.video_width,
        video_height=case.video_height,
        header_height=HEADER_HEIGHT,
        handle_width=HANDLE_WIDTH,
        table_width=case.table_width,
        available_width=case.available_width,
    )
    assert actual == case.expected


VIEW_DIMS = ViewDimensions(
    header_height=HEADER_HEIGHT,
    handle_width=HANDLE_WIDTH,
    handle_height=HANDLE_HEIGHT,
    table_width=300,
    table_height=200,
)


@pytest.fixture
def player_mock() -> MagicMock:
    mock = MagicMock(spec_set=PlayerService)
    mock.video_loaded = True
    mock.width = 854
    mock.height = 480
    return mock


@pytest.fixture
def settings_mock() -> MagicMock:
    mock = MagicMock(spec_set=ShellSettingsService)
    mock.layout_orientation = Qt.Orientation.Vertical.value
    return mock


@pytest.fixture
def main_window_service_mock() -> MagicMock:
    mock = MagicMock(spec_set=MainWindowService)
    mock.is_fullscreen = False
    mock.is_maximized = False
    mock.screen_width = 2560
    mock.screen_height = 1440
    mock.display_zoom_factor = 1.0
    mock.drop_shadow_margin = 0
    return mock


@pytest.fixture
def platform_service_mock() -> MagicMock:
    mock = MagicMock(spec_set=PlatformService)
    mock.capabilities = linux_desktop_capabilities()
    return mock


@pytest.fixture(autouse=True)
def configure_injections(
    common_bindings_with,
    player_mock,
    settings_mock,
    main_window_service_mock,
    platform_service_mock,
):
    def custom_bindings(binder: inject.Binder):
        binder.bind(PlayerService, player_mock)
        binder.bind(ShellSettingsService, settings_mock)
        binder.bind(MainWindowService, main_window_service_mock)
        binder.bind(PlatformService, platform_service_mock)

    common_bindings_with(custom_bindings)


@pytest.fixture
def service() -> VideoResizeService:
    return VideoResizeService()


def test_compute_resize_returns_none_when_fullscreen(service, main_window_service_mock):
    main_window_service_mock.is_fullscreen = True
    assert service.compute_resize(VIEW_DIMS) is None


def test_compute_resize_returns_none_when_maximized(service, main_window_service_mock):
    main_window_service_mock.is_maximized = True
    assert service.compute_resize(VIEW_DIMS) is None


def test_compute_resize_returns_none_when_no_video_loaded(service, player_mock):
    player_mock.video_loaded = False
    assert service.compute_resize(VIEW_DIMS) is None


USABLE_WIDTH = 1900
USABLE_HEIGHT = 950


@pytest.fixture
def screen_with_round_usable_area(main_window_service_mock) -> None:
    # The service leaves 5% of the screen unused.
    main_window_service_mock.screen_width = 2000
    main_window_service_mock.screen_height = 1000


class DoesNotFitCase(NamedTuple):
    name: str
    video_width: int
    video_height: int


@pytest.mark.parametrize(
    "case",
    [
        DoesNotFitCase(name="too wide and too tall", video_width=99999, video_height=99999),
        DoesNotFitCase(name="too wide only", video_width=99999, video_height=480),
        DoesNotFitCase(name="too tall only", video_width=854, video_height=99999),
        DoesNotFitCase(name="exactly as wide as the usable area", video_width=USABLE_WIDTH, video_height=480),
        DoesNotFitCase(name="exactly as tall as the usable area", video_width=854, video_height=USABLE_HEIGHT),
        DoesNotFitCase(name="wider than usable, inside the screen", video_width=USABLE_WIDTH + 50, video_height=480),
        DoesNotFitCase(name="taller than usable, inside the screen", video_width=854, video_height=USABLE_HEIGHT + 25),
    ],
    ids=lambda case: case.name,
)
@pytest.mark.usefixtures("screen_with_round_usable_area")
def test_compute_resize_returns_none_when_video_does_not_fit(service, player_mock, case: DoesNotFitCase):
    player_mock.width = case.video_width
    player_mock.height = case.video_height
    assert service.compute_resize(VIEW_DIMS) is None


def test_compute_resize_returns_none_when_screen_unavailable(service, main_window_service_mock):
    main_window_service_mock.screen_width = 0
    main_window_service_mock.screen_height = 0
    assert service.compute_resize(VIEW_DIMS) is None


def test_compute_resize_returns_vertical_layout(service):
    result = service.compute_resize(VIEW_DIMS)
    assert result == ResizeResult(
        window_width=854,
        window_height=726,
        table_width=854,
        table_height=200,
    )


def test_compute_resize_returns_horizontal_layout(service, settings_mock):
    settings_mock.layout_orientation = Qt.Orientation.Horizontal.value
    result = service.compute_resize(VIEW_DIMS)
    assert result == ResizeResult(
        window_width=1160,
        window_height=520,
        table_width=300,
        table_height=480,
    )


def test_compute_resize_raises_for_unknown_layout(service, settings_mock):
    settings_mock.layout_orientation = 999
    with pytest.raises(ValueError, match="Unexpected layout orientation"):
        service.compute_resize(VIEW_DIMS)


def test_compute_resize_applies_display_zoom_factor(service, main_window_service_mock):
    main_window_service_mock.display_zoom_factor = 2.0
    result = service.compute_resize(VIEW_DIMS)
    # Scaled video: 854/2 = 427, 480/2 = 240
    assert result == ResizeResult(
        window_width=427,
        window_height=486,
        table_width=427,
        table_height=200,
    )


def test_compute_resize_grows_window_by_drop_shadow_margin(service, main_window_service_mock):
    main_window_service_mock.drop_shadow_margin = 64
    result = service.compute_resize(VIEW_DIMS)
    assert result == ResizeResult(
        window_width=854 + 2 * 64,
        window_height=726 + 2 * 64,
        table_width=854,
        table_height=200,
    )


class ResizesOnVideoChangeCase(NamedTuple):
    name: str
    capabilities: PlatformCapabilities
    resizes_on_video_change: bool


@pytest.mark.parametrize(
    "case",
    [
        ResizesOnVideoChangeCase(
            name="desktop",
            capabilities=linux_desktop_capabilities(),
            resizes_on_video_change=True,
        ),
        ResizesOnVideoChangeCase(
            name="tiling desktop",
            capabilities=linux_tiling_capabilities(),
            resizes_on_video_change=False,
        ),
    ],
    ids=lambda case: case.name,
)
def test_resizes_on_video_change_follows_who_sizes_the_window(
    service,
    platform_service_mock,
    case: ResizesOnVideoChangeCase,
):
    platform_service_mock.capabilities = case.capabilities
    assert service.resizes_on_video_change is case.resizes_on_video_change


def test_compute_resize_ignores_who_sizes_the_window(service, platform_service_mock):
    platform_service_mock.capabilities = linux_tiling_capabilities()
    assert service.compute_resize(VIEW_DIMS) == ResizeResult(
        window_width=854,
        window_height=726,
        table_width=854,
        table_height=200,
    )
