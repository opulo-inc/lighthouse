# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from typing import override

from glimmer.common.threading.promise import Promise

from .gcodeio import AbstractGCodeIO


class GCodeIOStub(AbstractGCodeIO):
    requests: list[str]
    responses: list[str]

    def __init__(self):
        super().__init__()
        self.requests = []
        self.responses = []

    @override
    def send(self, cmd: str) -> Promise[str]:
        self.requests.append(cmd)
        p = Promise[str]()
        p.resolve(self.responses.pop(0))
        return p
