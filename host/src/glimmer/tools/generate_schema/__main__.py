# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from ulid import ULID

import glimmer.dogfood.app.feeders.photon.rpc
import glimmer.dogfood.app.feeders.rpc
import glimmer.dogfood.app.feeders.strip.rpc
import glimmer.dogfood.app.flight.rpc
import glimmer.dogfood.app.flows.bottom_camera.rpc
import glimmer.dogfood.app.flows.mechanical_home.rpc
import glimmer.dogfood.app.flows.primary_nozzle.rpc
import glimmer.dogfood.app.flows.secondary_nozzle.rpc
import glimmer.dogfood.app.flows.setup_photon_feeder.rpc
import glimmer.dogfood.app.flows.setup_strip_feeder.rpc
import glimmer.dogfood.app.flows.visual_home.rpc
import glimmer.dogfood.app.job.rpc
import glimmer.dogfood.app.preflight.boards.rpc
import glimmer.dogfood.app.preflight.feeders.rpc
import glimmer.dogfood.app.preflight.fiducial.rpc
import glimmer.dogfood.app.preflight.review.rpc
import glimmer.dogfood.app.projects.rpc
import glimmer.dogfood.app.rpc.app
import glimmer.dogfood.app.rpc.cameraio
import glimmer.dogfood.app.settings.rpc
import glimmer.dogfood.app.setup_wizard.basic_settings.rpc
import glimmer.dogfood.app.setup_wizard.camera_connection.rpc
import glimmer.dogfood.app.setup_wizard.machine_connection.rpc
import glimmer.dogfood.app.wizards.rpc
import glimmer.dogfood.common.rpc.meta_controller
import glimmer.dogfood.common.wizard.rpc
from glimmer.common import build_info, git, logging
from glimmer.common.geometry import Angle, Vec2, Vec3

from .collector import Collector
from .converter import Converter, Options, SimpleMapper

log = logging.named("converter")


# TODO: Eventually we should re-use rpc.Service and introspect all the controllers for their return types and
# argument types, but manually wiring this up for now isn't too bad.
SCHEMA = [
    build_info.BuildInfo,
    glimmer.dogfood.app.feeders.photon.rpc.ConfigUpdates,
    glimmer.dogfood.app.feeders.photon.rpc.PhotonFeeder,
    glimmer.dogfood.app.feeders.photon.rpc.PhotonFeedersList,
    glimmer.dogfood.app.feeders.photon.rpc.PhotonFeedersMap,
    glimmer.dogfood.app.feeders.rpc.Feeder,
    glimmer.dogfood.app.feeders.rpc.FeedersList,
    glimmer.dogfood.app.feeders.strip.rpc.ConfigUpdates,
    glimmer.dogfood.app.feeders.strip.rpc.StripFeeder,
    glimmer.dogfood.app.feeders.strip.rpc.StripFeedersList,
    glimmer.dogfood.app.feeders.strip.rpc.StripFeedersMap,
    glimmer.dogfood.app.flight.rpc.Flight,
    glimmer.dogfood.app.flows.bottom_camera.rpc.Flow,
    glimmer.dogfood.app.flows.mechanical_home.rpc.Flow,
    glimmer.dogfood.app.flows.primary_nozzle.rpc.Flow,
    glimmer.dogfood.app.flows.secondary_nozzle.rpc.Flow,
    glimmer.dogfood.app.flows.setup_photon_feeder.rpc.Flow,
    glimmer.dogfood.app.flows.setup_strip_feeder.rpc.Flow,
    glimmer.dogfood.app.flows.visual_home.rpc.Flow,
    glimmer.dogfood.app.job.rpc.Job,
    glimmer.dogfood.app.preflight.boards.rpc.BoardCheck,
    glimmer.dogfood.app.preflight.boards.rpc.Check,
    glimmer.dogfood.app.preflight.feeders.rpc.Flow,
    glimmer.dogfood.app.preflight.fiducial.rpc.Check,
    glimmer.dogfood.app.preflight.review.rpc.Flow,
    glimmer.dogfood.app.projects.rpc.ProjectsList,
    glimmer.dogfood.app.rpc.app.AppState,
    glimmer.dogfood.app.rpc.cameraio.CameraIOState,
    glimmer.dogfood.app.settings.rpc.SettingsState,
    glimmer.dogfood.app.setup_wizard.basic_settings.rpc.Check,
    glimmer.dogfood.app.setup_wizard.camera_connection.rpc.Check,
    glimmer.dogfood.app.setup_wizard.machine_connection.rpc.Check,
    glimmer.dogfood.app.wizards.rpc.Wizards,
    glimmer.dogfood.common.rpc.meta_controller.Meta,
    glimmer.dogfood.common.rpc.meta_controller.system_info.SystemInfo,
    glimmer.dogfood.common.wizard.rpc.Step,
    glimmer.dogfood.common.wizard.rpc.Wizard,
]


MAPPERS = [
    SimpleMapper(type=Vec2),
    SimpleMapper(type=Vec3),
    SimpleMapper(type=Angle),
    SimpleMapper(type=ULID),
]


def main():
    destroot = git.root() / "schema"

    collector = Collector()

    for schema in SCHEMA:
        collector.visit(schema)

    converter = Converter(
        collector=collector,
        options=Options(
            destination_root=destroot,
            mappers=MAPPERS,
        ),
    )
    converter.convert()

    log.success("All done!")


if __name__ == "__main__":
    main()
