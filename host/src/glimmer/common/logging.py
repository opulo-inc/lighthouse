# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import loglady

loglady.configure(once=True)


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
named = loglady.named
flush = loglady.flush
