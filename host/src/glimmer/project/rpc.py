# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pydantic
from ulid import ULID

from glimmer.common.jsonrpc import Request, method, service
from glimmer.common.jsonrpc.messages import ErrorCodes
from glimmer.common.jsonrpc.router import abort
from glimmer.project.project import DiscriminatedProjectItem, Project, ProjectItem
from glimmer.project.subsystem import ProjectSubsystem
from glimmer.subsystems.rpc import notify


@service(name="project")
class ProjectRPC:
    def __init__(self, project_subsys: ProjectSubsystem):
        super().__init__()
        self.project_subsys = project_subsys
        _ = self._actions.item_updated.connect(self._handle_item_updated)
        _ = self._actions.item_removed.connect(self._handle_item_removed)

    def _handle_item_updated(self, sender, *, defn):
        notify(Request(method="event.project.item_updated", params=[defn]))

    def _handle_item_removed(self, sender, *, ulid: ULID):
        notify(Request(method="event.project.item_removed", params=[str(ulid)]))

    @property
    def _project(self):
        return self.project_subsys.project

    @property
    def _actions(self):
        return self.project_subsys.actions

    @property
    def _registry(self):
        return self.project_subsys.registry

    @method()
    async def status(self):
        # TODO: Exclude all the defs, just return the board info
        with self._registry:
            return self._project

    @method()
    async def defns(self):
        with self._registry:
            # Exclude the board info, return all the the definitions
            return Project(
                script_defns=self._project.script_defns,
                part_defns=self._project.part_defns,
                fiducial_defns=self._project.fiducial_defns,
                board_defns=self._project.board_defns,
            )

    @method()
    async def find_item(self, ulid: str) -> ProjectItem | None:
        with self._registry:
            return self._actions.find_item(ulid)

    @method()
    async def update_item(self, item: dict):
        with self._registry:
            try:
                # Note: the item parameter for the RPC method is a simple "dict" because if it were
                # DiscriminatedProjectItem, the RPC plumbing would try to validate it before calling
                # this method, which means no Registry would be active and it would fail. So this code
                # moves validating the item from the RPC plumbing to within this method so we can be
                # sure the registry is active.
                parsed_item = pydantic.TypeAdapter(DiscriminatedProjectItem).validate_python(item)
                return self._actions.update_item(parsed_item)

            except pydantic.ValidationError as err:
                msg = f"Invalid arguments for update_item(): {err}"
                abort(msg, code=ErrorCodes.INVALID_PARAMS)

    @method()
    async def remove_item(self, ulid: str):
        with self._registry:
            return self._actions.remove_item(ulid)
