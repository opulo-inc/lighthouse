# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations


def parse_composite_format_spec(spec: str) -> tuple[str, str]:
    """Parses a composite format spec for geometric objects.

    The composite spec consists of a spec for scalar formatting followed by a spec for formatting the containing object,
    separated by a `:`. For example, `.2:s` would format numbers using `.2` and the object as `s` (short form).

    Example:

    - `f"{Circle(1, 2, 3):.2:s}" == "(1, 2, 3r)"`

    Common options:
    - `l`, `m`, and `s` specify long, medium (default), and short form representations. Long forms are more descriptive,
      like `Circle(x=10, y=12, radius=4)`, whereas short form uses minimal space, like `(10, 12, 4r)`.
    - `h` requests human-readable format, for example, angles will use degrees instead of radians.
    - `x` elides the class name for the object in long and medium form.

    Individual geometric objects may have additional options.
    """

    num_spec, _, options = spec.partition(":")

    if LONG_FORM not in options and MEDIUM_FORM not in options and SHORT_FORM not in options:
        options = MEDIUM_FORM + options

    if not num_spec:
        if LONG_FORM in options:
            num_spec = LONG_NUMSPEC
        elif SHORT_FORM in options:
            num_spec = SHORT_NUMSPEC
        else:
            num_spec = MEDIUM_NUMSPEC

    return num_spec, options


LONG_FORM = "l"  # long form is __repr__
MEDIUM_FORM = "m"
SHORT_FORM = "s"  # short / compact form uses the smallest available space
HUMAN_OPTION = "h"  # human - doesn't always have an effect, but for things like angle it can force printing as degrees
NO_CLASS_OPTION = "x"  # removes the classname
LONG_NUMSPEC = "0.6v"
MEDIUM_NUMSPEC = "0.4v"
SHORT_NUMSPEC = "0.2v"
