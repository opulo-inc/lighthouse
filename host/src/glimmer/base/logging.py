# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import textwrap
from typing import Any

import loglady

_ = loglady.configure(once=True)


trace = loglady.trace
debug = loglady.debug
info = loglady.info
warning = loglady.warning
warn = loglady.warn
success = loglady.success
error = loglady.error
exception = loglady.exception
bind = loglady.bind
flush = loglady.flush


def shorten(val: str | Any, length: int = 100, *, include_total_len: bool = True):
    val = str(val)
    shortened = textwrap.shorten(val, width=length, placeholder="…")

    if include_total_len and val != shortened:
        shortened += f" [{len(val)}]"

    return shortened
