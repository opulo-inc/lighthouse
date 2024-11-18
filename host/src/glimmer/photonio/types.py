# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pydantic


class PhotonError(RuntimeError):
    pass


class PhotonProtocolError(PhotonError):
    """An error from the protocol-level, typically not recoverable"""


class PhotonNoReplyError(PhotonError):
    """No feeder replied to the command"""


class PhotonFeederError(PhotonError):
    """There's an issue with a specific feeder"""


class FeederState(pydantic.BaseModel):
    address: int = 0
    present: bool = False
    uuid: str | None = None
    initialized: bool = False
    protocol_version: int | None = None
    feeding: bool = False
    distance_fed: int = 0

    def reset(self):
        self.present = False
        self.uuid = None
        self.initialized = False
        self.protocol_version = None
        self.feeding = False
        self.distance_fed = 0
