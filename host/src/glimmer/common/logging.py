# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import Any

import loglady
import loglady.magics

_ = loglady.configure(once=True, install_hook=False)


type Logger = loglady.Logger

log = loglady.log
trace = loglady.trace
debug = loglady.debug
info = loglady.info
warning = loglady.warning
warn = loglady.warn
success = loglady.success
error = loglady.error
exception = loglady.exception
bind = loglady.bind
prefix = loglady.magics.prefix
flush = loglady.flush


def shorten(val: str | Any, length: int = 100, *, include_total_len: bool = True):
    shortened = str(val)

    if len(val) > length:
        shortened = val[:length] + "…"

        if include_total_len:
            shortened += f" [{len(val)}]"

    return shortened
