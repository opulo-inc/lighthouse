# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

from glimmer.dogfood.app import managed_images


@pytest.fixture
def image_saver() -> managed_images.WriterStub:
    return managed_images.WriterStub()
