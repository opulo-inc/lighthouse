# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .job import JobConfig


class IPreflightWorkflowActions(Protocol):
    async def prompt(self, message: str, *options: str) -> str:
        """Prompt the user with a message and options, returning the selected option."""
        ...

    async def visual_home(self): ...
    async def calibrate_nozzle_offset(self, nozzle: str): ...
    async def calibrate_fiducial(self, board: str, reference: str): ...


@dataclass
class PreflightWorkflow:
    job_config: JobConfig
    actions: IPreflightWorkflowActions
    visual_home_checked: bool = False
    nozzle_offsets_checked: bool = False
    feeders_checked: bool = False
    board_poses_checked: bool = False

    state: tuple[str, ...] | str = "not_started"

    async def _prompt_yes_skip_or_cancel(self, message: str):
        # TODO: Handle cancel
        return await self.actions.prompt(message, "yes", "skip", "cancel") == "yes"

    async def run(self):
        self.state = "running"

        if await self._prompt_yes_skip_or_cancel("Check visual home?"):
            self.state = "checking_visual_home"

            while True:
                await self.actions.visual_home()
                if await self._prompt_yes_skip_or_cancel("Did visual home succeed?"):
                    break

        if await self._prompt_yes_skip_or_cancel("Check nozzle offsets?"):
            for nozzle in ("left", "right"):
                while True:
                    self.state = ("checking_nozzle_offsets", nozzle)

                    await self.actions.calibrate_nozzle_offset(nozzle)

                    if await self._prompt_yes_skip_or_cancel(f"Is {nozzle} nozzle centered?"):
                        break

        # TODO: Implement feeder check
        if await self._prompt_yes_skip_or_cancel("Check feeders?"):
            pass

        if await self._prompt_yes_skip_or_cancel("Check board poses?"):
            for board_name, board_config in self.job_config.boards.items():
                self.state = ("checking_boards", board_name)

                if not await self._prompt_yes_skip_or_cancel(f"Check {board_name} pose?"):
                    continue

                fiducials = board_config.fiducials()

                for fiducial in fiducials:
                    while True:
                        self.state = ("checking_fiducial", board_name, fiducial.info.reference)

                        await self.actions.calibrate_fiducial(board_name, fiducial.info.reference)

                        if await self._prompt_yes_skip_or_cancel(f"Is {fiducial.info.reference} centered?"):
                            break

        self.state = "done"
