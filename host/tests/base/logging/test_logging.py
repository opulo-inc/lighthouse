# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.base import logging

from ...utils import assert_dict_subset


def test_capture(log_output):
    logging.info("Hello!", some="extra", context="meep!")

    assert_dict_subset(log_output.pop(), dict(event="Hello!", log_level="info", some="extra", context="meep!"))

    err = None
    try:
        thing = {}
        thing["doesn't exist"]
    except KeyError as err_:
        err = err_
        logging.exception("oops!")

    output = log_output.pop()

    assert_dict_subset(output, dict(event="oops!", prefix=None, log_level="error", exception=...))

    exception = output.pop("exception")
    assert exception[:2] == (KeyError, err)
