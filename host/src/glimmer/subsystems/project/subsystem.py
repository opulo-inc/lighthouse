# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import cast

import pydantic

from glimmer.app.registry import REGISTRY
from glimmer.common.fura import IServiceContext
from glimmer.subsystems.rpc.subsystem import RPCServerSubsystem

from .demo import make_example_project
from .project import DiscriminatedProjectItem, Project, ProjectActions, ProjectItem
from .registry import Registry


class ProjectSubsystem:
    registry: Registry
    project: Project
    actions: ProjectActions

    def __init__(self, context: IServiceContext):
        super().__init__()
        self.context = context

        reg, project = make_example_project()
        self.registry = reg
        self.project = project
        self.actions = ProjectActions(self.project, registry=self.registry)

    def find_item(self, ulid):
        with self.registry:
            return self.actions.find_item(ulid)

    def update_item(self, item):
        with self.registry:
            # Note: the item parameter for the RPC method is a simple "dict" because if it were
            # DiscriminatedProjectItem, the RPC plumbing would try to validate it before calling
            # this method, which means no Registry would be active and it would fail. So this code
            # moves validating the item from the RPC plumbing to within this method so we can be
            # sure the registry is active.
            if not isinstance(item, pydantic.BaseModel):
                item = pydantic.TypeAdapter(DiscriminatedProjectItem).validate_python(item)

            result = self.actions.update_item(cast(ProjectItem, item))
            self.context.fire_event("project.item_updated", item)
            return result

    def remove_item(self, ulid: str):
        with self.registry:
            self.actions.remove_item(ulid)
            self.context.fire_event("project.item_removed", ulid)


def setup_subsystem(context: IServiceContext):
    from .rpc import ProjectRPC

    subsystem = ProjectSubsystem(context)

    context.register_command("project.get", lambda: subsystem.project)
    context.register_command(
        "project.get_defns",
        lambda: Project(
            script_defns=subsystem.project.script_defns,
            part_defns=subsystem.project.part_defns,
            fiducial_defns=subsystem.project.fiducial_defns,
            board_defns=subsystem.project.board_defns,
        ),
    )
    context.register_command("project.find_item", lambda ulid: subsystem.find_item(ulid))
    context.register_command("project.update_item", lambda item: subsystem.update_item(item))
    context.register_command("project.remove_item", lambda ulid: subsystem.update_item(ulid))

    # TODO: This should change once I figure out how RPCs should work.
    REGISTRY.get(RPCServerSubsystem).register(ProjectRPC(context))

    return subsystem
