# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common.fura import IServiceContext
from glimmer.common.jsonrpc import Notification, group, method
from glimmer.subsystems.rpc import notify

from .project import ProjectItem


@group("project")
class ProjectRPC:
    def __init__(self, context: IServiceContext):
        super().__init__()
        self.context = context
        context.listen("project.item_updated", self._handle_item_updated)
        context.listen("project.item_removed", self._handle_item_removed)

    def _handle_item_updated(self, item):
        notify(Notification("event.project.item_updated", item))

    def _handle_item_removed(self, ulid: str):
        notify(Notification("event.project.item_removed", [ulid]))

    @method()
    async def status(self):
        return await self.context.execute_command("project.get")

    @method()
    async def defns(self):
        return await self.context.execute_command("project.get_defns")

    @method()
    async def find_item(self, ulid: str) -> ProjectItem | None:
        return await self.context.execute_command("project.find_item", ulid)

    @method()
    async def update_item(self, item: dict):
        return await self.context.execute_command("project.update_item", item)

    @method()
    async def remove_item(self, ulid: str):
        return await self.context.execute_command("project.remove_item", ulid)
