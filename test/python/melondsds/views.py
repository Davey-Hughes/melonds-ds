"""
A frontend that answers RetroArch's video views calls.

A core tells a frontend where each emulated screen is in its frame
with ``RETRO_ENVIRONMENT_SET_VIDEO_VIEWS``,
and asks whether the frontend would use that
with ``RETRO_ENVIRONMENT_GET_VIDEO_VIEWS_STATUS``.
libretro.py doesn't know either call yet,
so this session answers them itself.
"""

from __future__ import annotations

import math
from ctypes import (
    POINTER,
    Structure,
    c_char_p,
    c_float,
    c_int,
    c_size_t,
    c_uint,
    c_void_p,
    cast,
)
from dataclasses import dataclass
from enum import IntEnum, IntFlag
from typing import Any, override

from libretro import PixelFormat, Session

_EXPERIMENTAL = 0x10000

#: ``RETRO_ENVIRONMENT_SET_VIDEO_VIEWS``
SET_VIDEO_VIEWS = 95 | _EXPERIMENTAL

#: ``RETRO_ENVIRONMENT_GET_VIDEO_VIEWS_STATUS``
GET_VIDEO_VIEWS_STATUS = 96 | _EXPERIMENTAL

#: ``RETRO_ENVIRONMENT_GET_VIDEO_SCREEN_BUFFER``
GET_VIDEO_SCREEN_BUFFER = 108 | _EXPERIMENTAL

#: ``RETRO_VIDEO_VIEWS_MAX``
VIEWS_MAX = 8

#: ``RETRO_VIDEO_SCREENS_MAX``
SCREENS_MAX = 8

#: ``RETRO_VIDEO_VIEW_EYE_NONE``
EYE_NONE = 0

#: ``RETRO_VIDEO_VIEW_EYE_LEFT``
EYE_LEFT = 1

#: ``RETRO_VIDEO_VIEW_EYE_RIGHT``
EYE_RIGHT = 2

#: ``RETRO_VIDEO_SCREEN_FORMAT_ARGB8888``
SCREEN_FORMAT_ARGB8888 = 0x100

_LAYER_EXTENT = 64.0
_IMAGE_MAX = 512


class ViewsStatus(IntFlag):
    """The ``RETRO_VIDEO_VIEWS_STATUS_`` flags."""

    NONE = 0

    #: The frontend would lay out a map sent now.
    PRESENTS = 1 << 0

    #: Both eyes are shown. Only set together with :attr:`PRESENTS`.
    STEREO = 1 << 1

    #: A headset is tracking. Only set together with :attr:`PRESENTS` and :attr:`STEREO`.
    HMD = 1 << 2

    #: The frontend honours ``retro_video_views::screens``.
    #: Only set together with :attr:`PRESENTS`.
    SCREENS = 1 << 3

    #: The frontend draws image screens and lends buffers for them.
    #: Only set together with :attr:`SCREENS`.
    IMAGES = 1 << 4

    #: The frontend draws ``LAYER`` screens with alpha blending.
    BLEND_ALPHA = 1 << 5

    #: The frontend draws ``LAYER`` screens with additive blending.
    BLEND_ADD = 1 << 6

    #: The frontend draws ``LAYER`` screens with multiplicative blending.
    BLEND_MULTIPLY = 1 << 7

    #: The frontend draws ``LAYER`` screens with opaque replacement blending.
    BLEND_NONE = 1 << 8


#: What a frontend in its 2D mode answers.
FLAT = ViewsStatus.PRESENTS

#: What a frontend in one of its stereo 3D modes answers.
STEREO = ViewsStatus.PRESENTS | ViewsStatus.STEREO

#: What a frontend showing a headset answers.
HEADSET = ViewsStatus.PRESENTS | ViewsStatus.STEREO | ViewsStatus.HMD

#: What a 2D frontend that honours screen info answers.
SCREENS = ViewsStatus.PRESENTS | ViewsStatus.SCREENS

#: What a stereo frontend that honours screen info answers.
STEREO_SCREENS = ViewsStatus.PRESENTS | ViewsStatus.STEREO | ViewsStatus.SCREENS

#: What a headset frontend that honours screen info answers.
HEADSET_SCREENS = (
    ViewsStatus.PRESENTS | ViewsStatus.STEREO | ViewsStatus.HMD | ViewsStatus.SCREENS
)


class ViewsFlag(IntFlag):
    """The ``RETRO_VIDEO_VIEWS_FLAG_`` flags."""

    NONE = 0

    #: The map's ``LEFT`` and ``RIGHT`` views were drawn from the frontend's eye poses.
    TRACKED = 1 << 0

    #: ``screens``, ``num_screens`` and ``screens_left_out`` are filled in.
    SCREENS = 1 << 1


class ScreenShow(IntEnum):
    """The ``RETRO_VIDEO_SCREEN_SHOW_`` values."""

    SHOWN = 0
    HIDDEN = 1
    OVER = 2
    LAYER = 3


class ScreenState(IntEnum):
    """The ``RETRO_VIDEO_SCREEN_STATE_`` values."""

    ACTIVE = 0
    BLANK = 1
    ABSENT = 2


class ScreenAnchor(IntEnum):
    """The ``RETRO_VIDEO_SCREEN_ANCHOR_`` values."""

    DEFAULT = 0
    TOP_LEFT = 1
    TOP = 2
    TOP_RIGHT = 3
    LEFT = 4
    RIGHT = 5
    BOTTOM_LEFT = 6
    BOTTOM = 7
    BOTTOM_RIGHT = 8


class ScreenFlag(IntFlag):
    """The ``RETRO_VIDEO_SCREEN_FLAG_`` flags."""

    NONE = 0
    NO_INPUT = 1 << 0
    EMPHASIS = 1 << 1
    PRIVATE = 1 << 2
    SHARP = 1 << 3
    INTEGER = 1 << 4
    GROUP_VERTICAL = 1 << 5
    UPRIGHT = 1 << 6
    LAYER_OFF = 1 << 7
    NO_SHADER = 1 << 8


class ScreenBlend(IntEnum):
    """The ``RETRO_VIDEO_SCREEN_BLEND_`` values."""

    ALPHA = 0
    ADD = 1
    MULTIPLY = 2
    NONE = 3


class retro_video_view(Structure):
    """Matches ``struct retro_video_view``."""

    _fields_ = (
        ("x", c_uint),
        ("y", c_uint),
        ("width", c_uint),
        ("height", c_uint),
        ("screen", c_uint),
        ("eye", c_uint),
        ("aspect_ratio", c_float),
    )


class retro_video_screen_image(Structure):
    """Matches ``struct retro_video_screen_image``."""

    _fields_ = (
        ("data", c_void_p),
        ("width", c_uint),
        ("height", c_uint),
        ("pitch", c_size_t),
        ("format", c_uint),
        ("aspect_ratio", c_float),
        ("serial", c_uint),
    )


class retro_video_screen(Structure):
    """Matches ``struct retro_video_screen``."""

    _fields_ = (
        ("name", c_char_p),
        ("flags", c_uint),
        ("state", c_uint),
        ("show", c_uint),
        ("base", c_uint),
        ("size", c_float),
        ("anchor", c_uint),
        ("opacity", c_float),
        ("order", c_uint),
        ("owners", c_uint),
        ("swap_with", c_uint),
        ("group", c_uint),
        ("image", POINTER(retro_video_screen_image)),
        ("blend", c_uint),
        ("z", c_uint),
        ("x", c_float),
        ("y", c_float),
        ("width", c_float),
        ("height", c_float),
    )


class retro_video_views(Structure):
    """Matches ``struct retro_video_views``."""

    _fields_ = (
        ("views", POINTER(retro_video_view)),
        ("num_views", c_uint),
        ("flags", c_uint),
        ("reference_space", c_int),
        ("recommended_view_width", c_uint),
        ("recommended_view_height", c_uint),
        ("num_screens", c_uint),
        ("screens", POINTER(retro_video_screen)),
        ("screens_left_out", POINTER(c_uint)),
    )


class retro_video_screen_buffer(Structure):
    """Matches ``struct retro_video_screen_buffer``."""

    _fields_ = (
        ("screen", c_uint),
        ("width", c_uint),
        ("height", c_uint),
        ("format", c_uint),
        ("data", c_void_p),
        ("pitch", c_size_t),
    )


@dataclass(frozen=True, slots=True)
class View:
    """One screen's rectangle in the frame, in pixels from the top left."""

    x: int
    y: int
    width: int
    height: int

    #: Screens are numbered from 0, and screen 0 is the primary.
    screen: int

    eye: int = EYE_NONE

    #: At or below zero means ``width / height``.
    aspect_ratio: float = 0.0


@dataclass(frozen=True, slots=True)
class ScreenImage:
    """The pixels of an image screen, matching ``struct retro_video_screen_image``."""

    data: int | None
    width: int
    height: int
    pitch: int
    format: int
    aspect_ratio: float = 0.0
    serial: int = 0


@dataclass(frozen=True, slots=True)
class Screen:
    """One screen's metadata in a view map, matching ``struct retro_video_screen``."""

    name: str | None = None
    flags: ScreenFlag = ScreenFlag(0)
    state: ScreenState = ScreenState.ACTIVE
    show: ScreenShow = ScreenShow.SHOWN
    base: int = 0
    size: float = 0.0
    anchor: int = 0
    opacity: float = 0.0
    order: int = 0
    owners: int = 0
    swap_with: int = 0
    group: int = 0
    image: ScreenImage | None = None
    blend: int = 0
    z: int = 0
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0


def _valid_image(im: ScreenImage) -> bool:
    """Validate one ``ScreenImage`` against RetroArch's rules."""
    px = {
        int(PixelFormat.RGB1555): 2,
        int(PixelFormat.XRGB8888): 4,
        int(PixelFormat.RGB565): 2,
        SCREEN_FORMAT_ARGB8888: 4,
    }.get(im.format, 0)
    if im.width <= 0 or im.height <= 0 or (px and im.pitch // px < im.width):
        return False
    if im.aspect_ratio > 0 and not 0.01 <= im.aspect_ratio <= 100:
        return False
    return True


def _valid_screens(screens: tuple[Screen, ...]) -> bool:
    """Validate ``screens`` against RetroArch's ``video_views_screen_validate`` rules."""
    num_screens = len(screens)
    if num_screens > SCREENS_MAX:
        return False

    first = 0
    while first < num_screens and screens[first].show == ScreenShow.LAYER:
        first += 1

    partner = [-1] * num_screens

    for i, screen in enumerate(screens):
        if screen.image is not None and not _valid_image(screen.image):
            return False

        if not 0 <= screen.show <= ScreenShow.LAYER:
            return False
        if not 0 <= screen.state <= ScreenState.ABSENT:
            return False
        if not 0 <= screen.base < num_screens:
            return False
        if not 0.0 <= screen.opacity <= 1.0:
            return False
        if (screen.flags & ScreenFlag.PRIVATE) and not screen.owners:
            return False

        if screen.show == ScreenShow.LAYER:
            if screens[screen.base].show > ScreenShow.HIDDEN:
                return False
            if screen.swap_with or screen.group:
                return False
            if (
                not -_LAYER_EXTENT <= screen.x <= _LAYER_EXTENT
                or not -_LAYER_EXTENT <= screen.y <= _LAYER_EXTENT
                or not 0.0 <= screen.width <= _LAYER_EXTENT
                or not 0.0 <= screen.height <= _LAYER_EXTENT
            ):
                return False
            if screen.image is None and (screen.width > 0.0) != (screen.height > 0.0):
                return False
        else:
            if not 0 <= screen.anchor <= ScreenAnchor.BOTTOM_RIGHT:
                return False
            if not math.isfinite(screen.size) or screen.size < 0.0:
                return False
            if screen.show == ScreenShow.OVER and (
                screens[screen.base].show == ScreenShow.OVER or screen.size > 1.0
            ):
                return False
            if screen.order < 0 or bool(screen.order) != bool(screens[first].order):
                return False

        if screen.swap_with:
            if screen.swap_with < 0 or screen.swap_with > num_screens:
                return False
            target = screen.swap_with - 1
            if target == i or screens[target].show == ScreenShow.LAYER:
                return False
            if (partner[i] >= 0 and partner[i] != target) or (
                partner[target] >= 0 and partner[target] != i
            ):
                return False
            partner[i] = target
            partner[target] = i

    return True


def _valid(views: tuple[View, ...], screens: tuple[Screen, ...] = ()) -> bool:
    """Apply the rules RetroArch's ``video_views_validate`` does."""
    if not views:
        # An empty map clears the one the frontend holds
        return True

    if len(views) > VIEWS_MAX or len(screens) > SCREENS_MAX:
        return False

    max_screen = len(screens) if screens else VIEWS_MAX
    count_none = [0] * VIEWS_MAX
    count_left = [0] * VIEWS_MAX
    count_right = [0] * VIEWS_MAX
    left: dict[int, View] = {}
    right: dict[int, View] = {}

    for view in views:
        if view.width <= 0 or view.height <= 0:
            return False
        if (
            view.x < 0
            or view.y < 0
            or view.x > 0xFFFFFFFF - view.width
            or view.y > 0xFFFFFFFF - view.height
        ):
            return False
        if not 0 <= view.screen < max_screen:
            return False
        if view.aspect_ratio > 0 and not 0.01 <= view.aspect_ratio <= 100:
            return False

        if view.eye == EYE_NONE:
            count_none[view.screen] += 1
        elif view.eye == EYE_LEFT:
            count_left[view.screen] += 1
            left[view.screen] = view
        elif view.eye == EYE_RIGHT:
            count_right[view.screen] += 1
            right[view.screen] = view
        else:
            return False

    if screens and not _valid_screens(screens):
        return False

    num_screens = len(screens) if screens else max(v.screen for v in views) + 1
    for screen in range(num_screens):
        if screens and screens[screen].image is not None:
            if count_none[screen] or count_left[screen] or count_right[screen]:
                return False
            continue
        if count_none[screen] == 1 and not count_left[screen] and not count_right[screen]:
            continue
        if (
            not count_none[screen]
            and count_left[screen] == 1
            and count_right[screen] == 1
            and left[screen].width == right[screen].width
            and left[screen].height == right[screen].height
        ):
            continue
        if (
            not count_none[screen]
            and not count_left[screen]
            and not count_right[screen]
            and screens
            and screens[screen].state == ScreenState.ABSENT
        ):
            continue
        return False

    return True


def _rules_left_out(screens: tuple[Screen, ...], status: ViewsStatus) -> int:
    """Return the bitmask of screens left out by map rules under ``status``."""
    out = 0
    for i, screen in enumerate(screens):
        is_layer = screen.show == ScreenShow.LAYER
        if screen.image is not None:
            im = screen.image
            if (
                not (status & ViewsStatus.IMAGES)
                or im.width > _IMAGE_MAX
                or im.height > _IMAGE_MAX
                or (
                    im.format not in (PixelFormat.XRGB8888, PixelFormat.RGB565)
                    and not (is_layer and im.format == SCREEN_FORMAT_ARGB8888)
                )
            ):
                out |= 1 << i
        if is_layer and (
            screen.blend > ScreenBlend.NONE
            or not (status & (ViewsStatus.BLEND_ALPHA << screen.blend))
        ):
            out |= 1 << i
    return out


def _read_screen_image(ptr: Any) -> ScreenImage | None:
    """Copy a ``retro_video_screen_image`` pointer into a :class:`ScreenImage`."""
    if not ptr:
        return None
    im = ptr[0]
    return ScreenImage(
        data=im.data,
        width=im.width,
        height=im.height,
        pitch=im.pitch,
        format=im.format,
        aspect_ratio=im.aspect_ratio,
        serial=im.serial,
    )


class ViewsSession(Session):
    """A session whose frontend may present video views."""

    def __init__(
        self, *args: Any, views_status: ViewsStatus | None = ViewsStatus.NONE, **kwargs: Any
    ) -> None:
        """
        Accept the same arguments as :class:`~libretro.Session`.

        :param views_status: What the frontend answers the status call with,
            or :obj:`None` for a frontend that doesn't know either call.
        """
        super().__init__(*args, **kwargs)

        #: What the frontend answers the status call with.
        #: Tests may change it between frames, as a player changing the stereo mode would.
        self.views_status = views_status

        #: The map the frontend holds; empty if the core never sent one or took it back.
        self.views: tuple[View, ...] = ()

        #: The screen info the frontend holds; empty if none was sent or the map cleared.
        self.screens: tuple[Screen, ...] = ()

        #: The flags of the last accepted map.
        self.map_flags: ViewsFlag = ViewsFlag(0)

        #: Every map the frontend accepted, in order.
        self.accepted_maps: list[tuple[View, ...]] = []

        #: Every map's screen info the frontend accepted, in order.
        self.accepted_screens: list[tuple[Screen, ...]] = []

        #: How many maps the frontend turned down.
        self.rejected_maps = 0

        #: How many times the core asked for the status.
        self.status_queries = 0

    @override
    def environment(self, cmd: int, data: c_void_p) -> bool:
        if cmd == GET_VIDEO_VIEWS_STATUS:
            return self._get_video_views_status(data)

        if cmd == SET_VIDEO_VIEWS:
            return self._set_video_views(data)

        return super().environment(cmd, data)

    def _get_video_views_status(self, data: c_void_p) -> bool:
        self.status_queries += 1
        if self.views_status is None or not data:
            return False

        cast(data, POINTER(c_uint))[0] = int(self.views_status)
        return True

    def _set_video_views(self, data: c_void_p) -> bool:
        if self.views_status is None or not data:
            return False

        arg = cast(data, POINTER(retro_video_views)).contents
        flags = ViewsFlag(arg.flags)
        has_screens = bool(flags & ViewsFlag.SCREENS)

        if arg.num_views == 0:
            if has_screens and arg.screens_left_out:
                arg.screens_left_out[0] = 0
            self.views = ()
            self.screens = ()
            self.map_flags = flags
            self.accepted_maps.append(())
            self.accepted_screens.append(())
            return True

        if arg.num_views > VIEWS_MAX or not arg.views:
            self.rejected_maps += 1
            return False

        views = tuple(
            View(
                view.x,
                view.y,
                view.width,
                view.height,
                view.screen,
                view.eye,
                view.aspect_ratio,
            )
            for view in (arg.views[i] for i in range(arg.num_views))
        )

        screens: tuple[Screen, ...] = ()
        if has_screens:
            if arg.num_screens > SCREENS_MAX or (arg.num_screens and not arg.screens):
                self.rejected_maps += 1
                return False

            screen_list: list[Screen] = []
            for i in range(arg.num_screens):
                s = arg.screens[i]
                if s.show > ScreenShow.LAYER or s.state > ScreenState.ABSENT:
                    self.rejected_maps += 1
                    return False
                is_layer = s.show == ScreenShow.LAYER
                screen_list.append(
                    Screen(
                        name=s.name.decode("utf-8") if s.name is not None else None,
                        flags=ScreenFlag(s.flags),
                        state=ScreenState(s.state),
                        show=ScreenShow(s.show),
                        base=s.base,
                        size=0.0 if is_layer else s.size,
                        anchor=0 if is_layer else s.anchor,
                        opacity=s.opacity,
                        order=0 if is_layer else s.order,
                        owners=s.owners,
                        swap_with=s.swap_with,
                        group=s.group,
                        image=_read_screen_image(s.image),
                        blend=s.blend if is_layer else 0,
                        z=s.z if is_layer else 0,
                        x=s.x if is_layer else 0.0,
                        y=s.y if is_layer else 0.0,
                        width=s.width if is_layer else 0.0,
                        height=s.height if is_layer else 0.0,
                    )
                )
            screens = tuple(screen_list)

        if not _valid(views, screens):
            self.rejected_maps += 1
            return False

        left_out = _rules_left_out(screens, self.views_status) if screens else 0
        if (self.views_status & ViewsStatus.HMD) and (flags & ViewsFlag.TRACKED):
            left_eyes = [
                v for v in views if v.eye == EYE_LEFT and not (left_out & (1 << v.screen))
            ]
            right_eyes = [
                v for v in views if v.eye == EYE_RIGHT and not (left_out & (1 << v.screen))
            ]
            if len(left_eyes) != 1 or len(right_eyes) != 1:
                self.rejected_maps += 1
                return False

        if has_screens and arg.screens_left_out:
            arg.screens_left_out[0] = left_out

        self.views = views
        self.screens = screens
        self.map_flags = flags
        self.accepted_maps.append(views)
        self.accepted_screens.append(screens)
        return True


__all__ = [
    "EYE_LEFT",
    "EYE_NONE",
    "EYE_RIGHT",
    "FLAT",
    "GET_VIDEO_SCREEN_BUFFER",
    "GET_VIDEO_VIEWS_STATUS",
    "HEADSET",
    "HEADSET_SCREENS",
    "SCREENS",
    "SCREENS_MAX",
    "SCREEN_FORMAT_ARGB8888",
    "SET_VIDEO_VIEWS",
    "STEREO",
    "STEREO_SCREENS",
    "Screen",
    "ScreenAnchor",
    "ScreenBlend",
    "ScreenFlag",
    "ScreenImage",
    "ScreenShow",
    "ScreenState",
    "VIEWS_MAX",
    "View",
    "ViewsFlag",
    "ViewsSession",
    "ViewsStatus",
]
