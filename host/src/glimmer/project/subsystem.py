# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from typing import override

from glimmer.common.subsystem import SimpleSubsystem
from glimmer.project.demo import make_example_project
from glimmer.project.project import Project, ProjectActions
from glimmer.project.registry import Registry


class ProjectSubsystem(SimpleSubsystem):
    registry: Registry
    project: Project
    actions: ProjectActions

    @override
    def setup(self):
        reg, project = make_example_project()
        self.registry = reg
        self.project = project
        self.actions = ProjectActions(self.project, registry=self.registry)
