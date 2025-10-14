# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from .actions import Actions
from .provider import IProvider
from .repository import Repository
from .runner import Runner
from .sequencer import Sequencer


@dataclass(kw_only=True, frozen=True, slots=True)
class Flight:
    provider: IProvider = field(repr=False)
    repository: Repository = field(repr=False)
    actions: Actions = field(repr=False)
    sequencer: Sequencer = field(repr=False)
    runner: Runner = field(repr=False)

    @classmethod
    def create(cls, *, provider: IProvider, repository: Repository):
        actions = Actions(provider=provider, repository=repository)
        sequencer = Sequencer(actions=actions, repository=repository)
        runner = Runner(
            sequencer=sequencer,
        )

        return cls(
            provider=provider,
            repository=repository,
            actions=actions,
            sequencer=sequencer,
            runner=runner,
        )
