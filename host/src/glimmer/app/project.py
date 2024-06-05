# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from typing import override

from glimmer.datamodel.demo import make_example_project
from glimmer.datamodel.project import Project, ProjectActions
from glimmer.datamodel.registry import Registry

from .subsystem import SimpleSubsystem


class ProjectSubsystem(SimpleSubsystem):
    _registry: Registry
    project: Project
    actions: ProjectActions

    @override
    def setup(self):
        reg, project = make_example_project()
        self._registry = reg
        self.project = project
        self._registry.activate()
        self.actions = ProjectActions(self.project)

    @override
    def start(self) -> None:
        pass

    @override
    def stop(self) -> None:
        pass
