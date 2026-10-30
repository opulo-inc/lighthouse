# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.dogfood.app import feeders, job, projects


@dataclass(kw_only=True, slots=True, frozen=True)
class Service:
    """Handles loading a project's data into services and gathering it back for saving."""

    projects: projects.Service
    job: job.Service
    feeders: feeders.Service

    def load(self, name: str):
        project = self.projects.load(name)
        self.apply(project)

    def apply(self, project: projects.Project):
        self.job.update(project.job)
        self.feeders.replace_all(project.feeders)

    def reload(self):
        self.load(self.job.get().name)

    def save(self):
        job = self.job.get()
        feeders = self.feeders.list()
        session = projects.Project(job=job, feeders=feeders)
        self.projects.save(session)
