# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import override

from ulid import ULID

from glimmer.base.jsonrpc import Request, method, service
from glimmer.project.project import DiscriminatedProjectItem, Project, ProjectItem
from glimmer.project.subsystem import ProjectSubsystem
from glimmer.rpc.base import AbstractRPCServerContext, BaseRPCService


@service(name="project")
class ProjectService(BaseRPCService):
    def __init__(self, server: AbstractRPCServerContext, project_subsys: ProjectSubsystem):
        super().__init__(server)
        self.project_subsys = project_subsys
        _ = self._actions.item_updated.connect(self._handle_item_updated)
        _ = self._actions.item_removed.connect(self._handle_item_removed)

    def _handle_item_updated(self, sender, *, defn):
        self.server.notify(Request(method="event.project.item_updated", params=[defn]))

    def _handle_item_removed(self, sender, *, ulid: ULID):
        self.server.notify(Request(method="event.project.item_removed", params=[str(ulid)]))

    @property
    def _project(self):
        return self.project_subsys.project

    @property
    def _actions(self):
        return self.project_subsys.actions

    @override
    async def setup(self):
        self.project_subsys.registry.activate()

    @method()
    async def status(self):
        # TODO: Exclude all the defs, just return the board info
        return self._project

    @method()
    async def defns(self):
        # Exclude the board info, return all the the definitions
        return Project(
            script_defns=self._project.script_defns,
            part_defns=self._project.part_defns,
            fiducial_defns=self._project.fiducial_defns,
            board_defns=self._project.board_defns,
        )

    @method()
    async def find_item(self, ulid: str) -> ProjectItem | None:
        return self._actions.find_item(ulid)

    @method()
    async def update_item(self, item: DiscriminatedProjectItem):
        return self._actions.update_item(item)

    @method()
    async def remove_item(self, ulid: str):
        return self._actions.remove_item(ulid)
