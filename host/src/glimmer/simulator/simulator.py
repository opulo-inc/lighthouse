# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from .models import LumenModel
from .visualizer import Visualizer


@dataclass
class Simulator:
    lumen: LumenModel = field(init=False)
    visualizer: Visualizer = field(init=False)

    def __post_init__(self):
        self.lumen = LumenModel()
        self.visualizer = Visualizer(model=self.lumen)

    def reset(self):
        self.lumen.reset()
