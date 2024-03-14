# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.base import logging


def test_capture(log_output):
    logging.info("Hello!", some="extra", context="meep!")
    assert log_output.pop() == dict(event="Hello!", prefix=None, log_level="info", some="extra", context="meep!")

    err = None
    try:
        thing = {}
        thing["doesn't exist"]
    except KeyError as err_:
        err = err_
        logging.exception("oops!")

    output = log_output.pop()
    exception = output.pop("exception")
    assert output == dict(event="oops!", prefix=None, log_level="error")
    assert exception[:2] == (KeyError, err)
