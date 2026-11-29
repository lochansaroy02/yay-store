# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 lochansaroy
"""Material 3 colour scheme from a single seed colour.

Tonal palettes follow the Material model: a palette keeps hue and chroma and
varies *tone* (perceptual lightness, CIE L*). Hue/chroma are taken in CIE LCh
(an approximation of Material's HCT space that needs no extra dependency),
and chroma is reduced per tone until the colour fits in sRGB.
"""

import math

# ----------------------------------------------------------------- colour math
_WHITE = (95.047, 100.0, 108.883)


def _lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _delin(c):
    c = 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
    return c * 255.0


def rgb_to_lch(r, g, b):
    r, g, b = _lin(r), _lin(g), _lin(b)
    x = (r * 0.4124 + g * 0.3576 + b * 0.1805) * 100
    y = (r * 0.2126 + g * 0.7152 + b * 0.0722) * 100
    z = (r * 0.0193 + g * 0.1192 + b * 0.9505) * 100

    def f(t):
        return t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116
    fx, fy, fz = f(x / _WHITE[0]), f(y / _WHITE[1]), f(z / _WHITE[2])
    L, a, bb = 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)
    return L, math.hypot(a, bb), math.degrees(math.atan2(bb, a)) % 360


def lch_to_rgb(L, C, h):
    """Returns (r, g, b) floats, possibly out of [0, 255]."""
    a, b = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
    fy = (L + 16) / 116
    fx, fz = fy + a / 500, fy - b / 200

    def finv(t):
        return t ** 3 if t ** 3 > 216 / 24389 else (116 * t - 16) / (24389 / 27)
    x, y, z = finv(fx) * _WHITE[0] / 100, finv(fy) * _WHITE[1] / 100, finv(fz) * _WHITE[2] / 100
    r = x * 3.2406 + y * -1.5372 + z * -0.4986
    g = x * -0.9689 + y * 1.8758 + z * 0.0415
    bl = x * 0.0557 + y * -0.2040 + z * 1.0570
    return _delin(r), _delin(g), _delin(bl)


def tone(hue, chroma, t):
    """Colour at tone t (0-100) with the given hue, reducing chroma into sRGB."""
    if t <= 0:
        return (0, 0, 0)
    if t >= 100:
        return (255, 255, 255)
    def inside(cc):
        return all(-0.5 <= v <= 255.5 for v in lch_to_rgb(t, cc, hue))

    if inside(chroma):
        best = lch_to_rgb(t, chroma, hue)
    else:   # largest chroma that still fits in sRGB
        lo, hi = 0.0, chroma
        for _ in range(24):
            mid = (lo + hi) / 2
            if inside(mid):
                lo = mid
            else:
                hi = mid
        best = lch_to_rgb(t, lo, hue)
    r, g, b = best or lch_to_rgb(t, 0, hue)
    return tuple(int(round(min(255, max(0, v)))) for v in (r, g, b))


# ----------------------------------------------------------------- scheme
def scheme(seed_rgb, dark=True):
    """Material 3 colour roles ("tonal spot" variant) as '#rrggbb' strings."""
    _L, C, h = rgb_to_lch(*seed_rgb)
    grey = C < 8                                  # achromatic accent: stay monochrome
    pal = {
        "p": (h, C * 2 if grey else max(48.0, min(C, 72.0))),   # primary keeps the accent's character
        "s": (h, C if grey else 20.0),            # secondary: same hue, muted
        "t": ((h + 60) % 360, C if grey else 30.0),   # tertiary: hue-rotated contrast
        "n": (h, 0.0 if grey else 5.0),           # neutral surfaces, tinted by the accent
        "nv": (h, 0.0 if grey else 10.0),         # neutral variant (outlines, secondary text)
        "e": (25.0, 70.0),                        # error
    }

    def c(key, t):
        hh, cc = pal[key]
        return "#%02x%02x%02x" % tone(hh, cc, t)

    if dark:
        roles = {
            "primary": c("p", 80), "onPrimary": c("p", 20),
            "primaryContainer": c("p", 30), "onPrimaryContainer": c("p", 90),
            "secondary": c("s", 80), "onSecondary": c("s", 20),
            "secondaryContainer": c("s", 30), "onSecondaryContainer": c("s", 90),
            "tertiary": c("t", 80), "onTertiary": c("t", 20),
            "tertiaryContainer": c("t", 30), "onTertiaryContainer": c("t", 90),
            "error": c("e", 80), "onError": c("e", 20),
            "errorContainer": c("e", 30), "onErrorContainer": c("e", 90),
            "surface": c("n", 6), "surfaceDim": c("n", 6), "surfaceBright": c("n", 24),
            "surfaceContainerLowest": c("n", 4), "surfaceContainerLow": c("n", 10),
            "surfaceContainer": c("n", 12), "surfaceContainerHigh": c("n", 17),
            "surfaceContainerHighest": c("n", 22),
            "onSurface": c("n", 90), "onSurfaceVariant": c("nv", 80),
            "outline": c("nv", 60), "outlineVariant": c("nv", 30),
            "inverseSurface": c("n", 90), "inverseOnSurface": c("n", 20),
            "inversePrimary": c("p", 40),
        }
    else:
        roles = {
            "primary": c("p", 40), "onPrimary": c("p", 100),
            "primaryContainer": c("p", 90), "onPrimaryContainer": c("p", 10),
            "secondary": c("s", 40), "onSecondary": c("s", 100),
            "secondaryContainer": c("s", 90), "onSecondaryContainer": c("s", 10),
            "tertiary": c("t", 40), "onTertiary": c("t", 100),
            "tertiaryContainer": c("t", 90), "onTertiaryContainer": c("t", 10),
            "error": c("e", 40), "onError": c("e", 100),
            "errorContainer": c("e", 90), "onErrorContainer": c("e", 10),
            "surface": c("n", 98), "surfaceDim": c("n", 87), "surfaceBright": c("n", 98),
            "surfaceContainerLowest": c("n", 100), "surfaceContainerLow": c("n", 96),
            "surfaceContainer": c("n", 94), "surfaceContainerHigh": c("n", 92),
            "surfaceContainerHighest": c("n", 90),
            "onSurface": c("n", 10), "onSurfaceVariant": c("nv", 30),
            "outline": c("nv", 50), "outlineVariant": c("nv", 80),
            "inverseSurface": c("n", 20), "inverseOnSurface": c("n", 95),
            "inversePrimary": c("p", 80),
        }
    return roles


def contrast(c1, c2):
    def lum(hexc):
        r, g, b = (int(hexc[i:i + 2], 16) for i in (1, 3, 5))
        return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)
    a, b = sorted((lum(c1), lum(c2)), reverse=True)
    return (a + 0.05) / (b + 0.05)
