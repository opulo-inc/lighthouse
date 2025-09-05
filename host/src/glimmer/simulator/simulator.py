# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from glimmer.common.pathlib_ext import PathLikeOrStr

from .models import Lumen
from .visualizer import Visualizer


@dataclass
class Simulator:
    lumen: Lumen = field(init=False)
    visualizer: Visualizer = field(init=False)

    def __post_init__(self):
        self.lumen = Lumen()
        self.visualizer = Visualizer(lumen=self.lumen)

    def reset(self):
        self.lumen.reset()

    def load_config(self, path: PathLikeOrStr, *, reset_first: bool = True) -> None:
        # NOTE: late import to avoid circular dependency issues- this method is really here as a helpful shortcut,
        # so we can tolerate some layering violations. :)
        from glimmer.simulator.shells.configfile_shell import load_config  # noqa: PLC0415

        load_config(self, path, reset_first=reset_first)
