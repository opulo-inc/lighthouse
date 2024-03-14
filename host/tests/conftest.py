# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest
import structlog.testing


@pytest.fixture(name="log_output")
def log_output():
    with structlog.testing.capture_logs() as entries:
        yield entries
