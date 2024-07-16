# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from .demo import make_example_project
from .project import Project, ProjectActions
from .registry import Registry


class ProjectSubsystem:
    registry: Registry
    project: Project
    actions: ProjectActions

    def __init__(self):
        super().__init__()

        reg, project = make_example_project()
        self.registry = reg
        self.project = project
        self.actions = ProjectActions(self.project, registry=self.registry)


def setup_subsystem(context):
    from .rpc import ProjectRPC

    subsystem = ProjectSubsystem()
    context.register_subsystem(ProjectSubsystem, subsystem)
    context.register_rpc(ProjectRPC(subsystem))

    return subsystem
