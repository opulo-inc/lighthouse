# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path

from glimmer.common import logging

NO_SIGNAL_JPEG: bytes = (Path(__file__).parent / "nosignal.jpg").read_bytes()

LOG = logging.bind(prefix="mjpeg")
