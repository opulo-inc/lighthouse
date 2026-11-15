# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path

from glimmer.dogfood.app import projects as projectspkg
from glimmer.dogfood.app import settings as settingspkg

_FEEDERS_BANNER = """\
#
# Imported from openpnp
#
# NOTE: You must finish configuring feeders. The importer grabs photon feeder floor positions from openpnp, but it
# isn't able to determine the part and feed distance, as shown below.
#
# [[feeders]]
# type = "photon"
# name = "photon:1"
# address = 1
# position = [50, 100, 5]
# is_enabled = true               # Set to true
# part = "R-0805-330R"            # Set to a valid part name
# rotation = 0                    # Set to the part's rotation in the tape
# feed_distance_mm = 4.0          # Set to the tape pitch
#

"""


def save_project(path: Path | str, project: projectspkg.Project):
    path = Path(path)

    projectspkg.toml.encoder.encode_to(project, path)

    content = path.read_text()
    content = f"{_FEEDERS_BANNER}\n{content}"
    path.write_text(content)


def save_settings(path: Path | str, settings: settingspkg.FullSettings):
    settingspkg.toml.encoder.encode_to(settings, path)
