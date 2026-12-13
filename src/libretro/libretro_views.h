/*
    Copyright 2026 Davey Hughes

    melonDS DS is free software: you can redistribute it and/or modify it under
    the terms of the GNU General Public License as published by the Free
    Software Foundation, either version 3 of the License, or (at your option)
    any later version.

    melonDS DS is distributed in the hope that it will be useful, but WITHOUT ANY
    WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS
    FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.

    You should have received a copy of the GNU General Public License along
    with melonDS DS. If not, see http://www.gnu.org/licenses/.
*/
#ifndef MELONDS_DS_LIBRETRO_VIEWS_H
#define MELONDS_DS_LIBRETRO_VIEWS_H

#include <limits.h>
#include <stddef.h>
#include <libretro.h>

// RetroArch's video views API as of libretro/RetroArch#20205,
// until the libretro.h that libretro-common ships has it.
#ifndef RETRO_ENVIRONMENT_SET_VIDEO_VIEWS

#define RETRO_ENVIRONMENT_SET_VIDEO_VIEWS (95 | RETRO_ENVIRONMENT_EXPERIMENTAL)
#define RETRO_ENVIRONMENT_GET_VIDEO_VIEWS_STATUS (96 | RETRO_ENVIRONMENT_EXPERIMENTAL)

/* Flags of RETRO_ENVIRONMENT_GET_VIDEO_VIEWS_STATUS. PRESENTS: the frontend
 * would lay out a valid map sent now, whether or not one is set. STEREO:
 * both eyes are shown; only set together with PRESENTS. */
#define RETRO_VIDEO_VIEWS_STATUS_PRESENTS (1 << 0)
#define RETRO_VIDEO_VIEWS_STATUS_STEREO   (1 << 1)
/** A headset session is running and head tracking is available:
 * RETRO_ENVIRONMENT_GET_VR_FRAME_STATE and GET_VR_HEAD_POSE answer, and a
 * map with RETRO_VIDEO_VIEWS_FLAG_TRACKED becomes the head-tracked view.
 * Only set together with PRESENTS and STEREO. A core learns about a
 * headset from this bit only: SET_VIDEO_VIEWS returning true means the
 * map was accepted, headset or not. */
#define RETRO_VIDEO_VIEWS_STATUS_HMD      (1 << 2)
/* The frontend honours retro_video_views::screens: names, show, state,
 * RETRO_VIDEO_SCREEN_FLAG_NO_INPUT and RETRO_VIDEO_SCREEN_FLAG_UPRIGHT
 * (a screen it cannot draw upright is left out while the core's
 * rotation is not 0). Only set together with PRESENTS. */
#define RETRO_VIDEO_VIEWS_STATUS_SCREENS  (1 << 3)
/* The frontend draws image screens and lends buffers for them. Only set
 * together with SCREENS. */
#define RETRO_VIDEO_VIEWS_STATUS_IMAGES   (1 << 4)
/* The frontend draws LAYER screens with this blend in its main window.
 * Only set together with SCREENS. A layer whose blend has no flag set
 * is left out. A core sends LAYER screens only while one is set. */
#define RETRO_VIDEO_VIEWS_STATUS_BLEND_ALPHA    (1 << 5)
#define RETRO_VIDEO_VIEWS_STATUS_BLEND_ADD      (1 << 6)
#define RETRO_VIDEO_VIEWS_STATUS_BLEND_MULTIPLY (1 << 7)
#define RETRO_VIDEO_VIEWS_STATUS_BLEND_NONE     (1 << 8)

/* The eye a view shows; see RETRO_ENVIRONMENT_SET_VIDEO_VIEWS. */
#define RETRO_VIDEO_VIEW_EYE_NONE  0
#define RETRO_VIDEO_VIEW_EYE_LEFT  1
#define RETRO_VIDEO_VIEW_EYE_RIGHT 2

/* The most views one map may hold. */
#define RETRO_VIDEO_VIEWS_MAX      8
/* The most screens one map may describe. */
#define RETRO_VIDEO_SCREENS_MAX    8
/** The map's one LEFT and one RIGHT view were drawn from this frame's
 * RETRO_ENVIRONMENT_GET_VR_FRAME_STATE eye poses and fields of view.
 * While RETRO_VIDEO_VIEWS_STATUS_HMD is set, the frontend shows those two
 * as the headset's head-tracked view and every other view as a screen.
 * Without HMD the flag changes nothing. While HMD is set, a map with the
 * flag and any views must hold exactly one LEFT and one RIGHT view, or it
 * is refused; an empty map clears the views whatever its flags. */
#define RETRO_VIDEO_VIEWS_FLAG_TRACKED (1 << 0)
/* screens, num_screens and screens_left_out are filled in. Without this
 * flag the frontend reads nothing past recommended_view_height. */
#define RETRO_VIDEO_VIEWS_FLAG_SCREENS (1 << 1)

enum retro_vr_reference_space {
   RETRO_VR_REFERENCE_SPACE_LOCAL = 0,  /* seated: origin = head at session start/recenter */
   RETRO_VR_REFERENCE_SPACE_STAGE = 1,  /* standing: origin = floor */
   RETRO_VR_REFERENCE_SPACE_DUMMY = INT_MAX
};

/**
 * One view of the frame.
 * @see RETRO_ENVIRONMENT_SET_VIDEO_VIEWS
 */
struct retro_video_view
{
   /** The view's rectangle in the frame, from the top-left as displayed. */
   unsigned x;
   unsigned y;
   unsigned width;
   unsigned height;
   /** Screen number, from 0. */
   unsigned screen;
   /** One of the \c RETRO_VIDEO_VIEW_EYE_ values. */
   unsigned eye;
   /** Display aspect ratio; at or below zero means \c width / \c height. */
   float aspect_ratio;
};

/* retro_video_screen::show, a default the user's choice overrides. HIDDEN:
 * drawn nowhere. OVER: drawn over screen base, at anchor, only where and
 * while base is drawn; an output that cannot draw one screen over another
 * treats it as HIDDEN. LAYER: drawn in screen base's stack, at x, y, width
 * and height in base's extent, with blend, in z order. */
#define RETRO_VIDEO_SCREEN_SHOW_SHOWN  0
#define RETRO_VIDEO_SCREEN_SHOW_HIDDEN 1
#define RETRO_VIDEO_SCREEN_SHOW_OVER   2
#define RETRO_VIDEO_SCREEN_SHOW_LAYER  3

/* retro_video_screen::state, live. BLANK keeps the screen's place and draws
 * it black; ABSENT takes it out of the layout. */
#define RETRO_VIDEO_SCREEN_STATE_ACTIVE 0
#define RETRO_VIDEO_SCREEN_STATE_BLANK  1
#define RETRO_VIDEO_SCREEN_STATE_ABSENT 2

/* retro_video_screen::anchor: where an OVER screen sits on screen base. */
#define RETRO_VIDEO_SCREEN_ANCHOR_DEFAULT      0
#define RETRO_VIDEO_SCREEN_ANCHOR_TOP_LEFT     1
#define RETRO_VIDEO_SCREEN_ANCHOR_TOP          2
#define RETRO_VIDEO_SCREEN_ANCHOR_TOP_RIGHT    3
#define RETRO_VIDEO_SCREEN_ANCHOR_LEFT         4
#define RETRO_VIDEO_SCREEN_ANCHOR_RIGHT        5
#define RETRO_VIDEO_SCREEN_ANCHOR_BOTTOM_LEFT  6
#define RETRO_VIDEO_SCREEN_ANCHOR_BOTTOM       7
#define RETRO_VIDEO_SCREEN_ANCHOR_BOTTOM_RIGHT 8

/* retro_video_screen::flags. NO_INPUT: pointer, touch and light gun input
 * pass through it; for a screen drawn over or beside the one that takes
 * the input. EMPHASIS: the lowest-numbered emphasised screen gets a
 * layout's large slot under Auto. PRIVATE: in netplay, shown only where an
 * owner plays locally. SHARP, INTEGER: nearest filtering and integer scale
 * by default. GROUP_VERTICAL: on a group's lowest-numbered screen, the
 * group stacks top to bottom. UPRIGHT: RETRO_ENVIRONMENT_SET_ROTATION does
 * not turn the screen; a frontend that cannot draw it upright leaves it
 * out while the core's rotation is not 0. LAYER_OFF: on a LAYER, off until
 * the user turns it on; ignored on other screens. NO_SHADER: drawn without
 * the frontend's shader for the game until the user picks one for the
 * screen. */
#define RETRO_VIDEO_SCREEN_FLAG_NO_INPUT       (1 << 0)
#define RETRO_VIDEO_SCREEN_FLAG_EMPHASIS       (1 << 1)
#define RETRO_VIDEO_SCREEN_FLAG_PRIVATE        (1 << 2)
#define RETRO_VIDEO_SCREEN_FLAG_SHARP          (1 << 3)
#define RETRO_VIDEO_SCREEN_FLAG_INTEGER        (1 << 4)
#define RETRO_VIDEO_SCREEN_FLAG_GROUP_VERTICAL (1 << 5)
#define RETRO_VIDEO_SCREEN_FLAG_UPRIGHT        (1 << 6)
#define RETRO_VIDEO_SCREEN_FLAG_LAYER_OFF      (1 << 7)
#define RETRO_VIDEO_SCREEN_FLAG_NO_SHADER      (1 << 8)

/* retro_video_screen::blend, read on a LAYER screen. An open list: a
 * frontend leaves out a layer whose blend it does not draw and says
 * which it draws with the RETRO_VIDEO_VIEWS_STATUS_BLEND_ flags.
 * Each channel is a stored 8-bit value read as 0 to 1 (v / 255), not
 * linear light. s is the layer's colour after the frontend's shading, d
 * the stack's colour under it. a is the pixel's alpha times the layer's
 * opacity (1 when opacity is 0); the pixel's alpha is 1 for a layer from
 * the frame and for XRGB8888 and RGB565 images.
 *   ALPHA:    d' = s * a + d * (1 - a)
 *   ADD:      d' = min(1, d + s * a)
 *   MULTIPLY: d' = d * (1 - a + s * a)
 *   NONE:     d' = s; alpha and opacity are not read. */
#define RETRO_VIDEO_SCREEN_BLEND_ALPHA    0
#define RETRO_VIDEO_SCREEN_BLEND_ADD      1
#define RETRO_VIDEO_SCREEN_BLEND_MULTIPLY 2
#define RETRO_VIDEO_SCREEN_BLEND_NONE     3

/* For image screens only: 32 bits per pixel in native byte order,
 * alpha in the top 8 bits and red, green, blue below, as in
 * RETRO_PIXEL_FORMAT_XRGB8888. Straight alpha, not premultiplied.
 * Outside enum retro_pixel_format's values. */
#define RETRO_VIDEO_SCREEN_FORMAT_ARGB8888 0x100

/**
 * The pixels of a screen that is not in the frame, as the player sees
 * the screen: the first row is its top. RGB565 is in native byte order,
 * as for retro_video_refresh_t.
 * @see RETRO_ENVIRONMENT_GET_VIDEO_SCREEN_BUFFER
 */
struct retro_video_screen_image
{
   const void *data;      /* NULL allowed when serial is unchanged */
   unsigned width;
   unsigned height;
   size_t pitch;          /* bytes per row */
   unsigned format;       /* RETRO_PIXEL_FORMAT_XRGB8888 or _RGB565;
                             RETRO_VIDEO_SCREEN_FORMAT_ARGB8888 on a LAYER */
   float aspect_ratio;    /* as retro_video_view::aspect_ratio */
   unsigned serial;       /* changes exactly when the pixels change */
};

/**
 * One screen of a map. A field left zero keeps the frontend's usual
 * behaviour.
 * @see RETRO_VIDEO_VIEWS_FLAG_SCREENS
 */
struct retro_video_screen
{
   const char *name;      /* UTF-8; NULL: the frontend names it */
   unsigned flags;        /* RETRO_VIDEO_SCREEN_FLAG_ */
   unsigned state;        /* RETRO_VIDEO_SCREEN_STATE_, live */
   unsigned show;         /* RETRO_VIDEO_SCREEN_SHOW_, a default */
   unsigned base;         /* screen it is sized against; OVER: drawn over;
                             LAYER: the stack's root */
   float size;            /* share of base's shown height; 0 = default */
   unsigned anchor;       /* SHOW_OVER: RETRO_VIDEO_SCREEN_ANCHOR_ */
   float opacity;         /* SHOW_OVER: 0 = the frontend's default;
                             LAYER: 0 = full */
   unsigned order;        /* layout position, 1 and up; 0 on every screen =
                             screen number */
   unsigned owners;       /* bit n: on input port n (a VMU: its
                             controller's port); 0 = none */
   unsigned swap_with;    /* screen + 1; 0 = none */
   unsigned group;        /* panorama group, 1 and up; 0 = none */
   const struct retro_video_screen_image *image; /* NULL: from views */
   unsigned blend;        /* LAYER: RETRO_VIDEO_SCREEN_BLEND_ */
   unsigned z;            /* LAYER: order in base's stack, lowest first */
   float x;               /* LAYER: rectangle in base's extent, where */
   float y;               /*   base spans 0 to 1 both ways; width and */
   float width;           /*   height 0: base's extent; one of them 0 */
   float height;          /*   on an image: from the image's aspect */
};

/**
 * The argument of \c RETRO_ENVIRONMENT_SET_VIDEO_VIEWS.
 */
struct retro_video_views
{
   const struct retro_video_view *views;
   unsigned num_views;

   /** RETRO_VIDEO_VIEWS_FLAG_ values. */
   unsigned flags;

   /**
    * The space a TRACKED map's poses are in: LOCAL (seated) or STAGE
    * (standing, LOCAL where the runtime has none).
    */
   enum retro_vr_reference_space reference_space;

   /**
    * Output, while RETRO_VIDEO_VIEWS_STATUS_HMD is set: the recommended
    * size of one eye's render target; 0 otherwise.
    * The frontend does not change the core's geometry for it: a core
    * that draws at this size reports its new frame size with
    * RETRO_ENVIRONMENT_SET_SYSTEM_AV_INFO.
    */
   unsigned recommended_view_width;
   unsigned recommended_view_height;

   /** Read only with RETRO_VIDEO_VIEWS_FLAG_SCREENS. */
   unsigned num_screens;
   const struct retro_video_screen *screens;
   unsigned *screens_left_out; /* NULL, or set when the map is accepted:
                                  bit n: screen n was left out */
};

#define RETRO_ENVIRONMENT_GET_VIDEO_SCREEN_BUFFER (108 | RETRO_ENVIRONMENT_EXPERIMENTAL)

/**
 * The argument of \c RETRO_ENVIRONMENT_GET_VIDEO_SCREEN_BUFFER.
 */
struct retro_video_screen_buffer
{
   unsigned screen;                /* in */
   unsigned width;                 /* in */
   unsigned height;                /* in */
   unsigned format;                /* in, as retro_video_screen_image's */
   void *data;                     /* out */
   size_t pitch;                   /* out */
};

#endif

#endif //MELONDS_DS_LIBRETRO_VIEWS_H
