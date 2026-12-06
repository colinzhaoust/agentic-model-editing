"""The five colours of this repository, and what each one means. Read next: assets/make_sketches.py.

Every picture takes its colours from here: the sketches (assets/make_sketches.py), the data figures
(analysis/make_figures.py) and the map (related_work/render_map.py). No other file defines a colour code;
lighter and darker greys are made from these five with tint() and shade().

Contrast against white (WCAG formula, computed by contrast() below): navy 12.0 : 1, blue 4.4 : 1, grey
3.3 : 1, green 3.4 : 1, orange 3.2 : 1. All five pass 3 : 1 for marks; only navy passes 4.5 : 1 for small
text, so running text is navy and coloured text is large and bold.
"""
NAVY = '#0d366b'    # ink: outlines and all running text, in sketches and data figures alike
BLUE = '#2a78d6'    # the edit, and what it changes
ORANGE = '#eb6834'  # the look-alike: a placebo, a false passage, a confound
GREEN = '#2e9e6b'   # the referee's verdict: a tick, the right reply (sketches only)
GREY = '#8f8e89'    # the unedited model and the baselines; anything inactive or spent

NAMES = {NAVY: 'navy', BLUE: 'blue', ORANGE: 'orange', GREEN: 'green', GREY: 'grey'}


def _rgb(colour):
    return [int(colour[i:i + 2], 16) for i in (1, 3, 5)]


def tint(colour, share):
    """The colour mixed with white; share is the part of the colour that stays (1 = unchanged)."""
    return '#' + ''.join(f'{round(255 - (255 - v) * share):02x}' for v in _rgb(colour))


def shade(colour, share):
    """The colour mixed with black; share is the part of the colour that stays (1 = unchanged)."""
    return '#' + ''.join(f'{round(v * share):02x}' for v in _rgb(colour))


def contrast(colour):
    """WCAG contrast ratio of a colour against white."""
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = _rgb(colour)
    return 1.05 / (0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b) + 0.05)


assert all(contrast(c) >= 3.0 for c in NAMES), 'a palette colour is below 3 : 1 against white'
