# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import threading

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


@pytest.mark.asyncio()
async def test_async_capture(log_output):
    logger = logging.logger()

    await logger.ainfo("Hello!", some="extra", context="meep!")

    output = log_output.pop()

    # Check for the stuff we passed in.
    assert_dict_subset(output, dict(event="Hello!", log_level="info", some="extra", context="meep!"))

    # Check for context that should've been eagerly captured
    current_thread = threading.current_thread()

    assert_dict_subset(
        output,
        dict(
            func_name="test_async_capture",
            pathname=__file__,
            module="test_logging",
            lineno=...,
            thread_native_id=current_thread.native_id,
            thread_name=current_thread.name,
        ),
    )
