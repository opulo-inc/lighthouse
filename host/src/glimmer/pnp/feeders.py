# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import Protocol

from glimmer.common.geometry import Vec3


class IFeeder(Protocol):
    def has_part(self, part: str) -> bool: ...
    def feed_part(self, part: str) -> Vec3: ...
