# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from ulid import ULID

import glimmer.dogfood.app.checks.bottom_camera.rpc
import glimmer.dogfood.app.checks.mechanical_home.rpc
import glimmer.dogfood.app.checks.primary_nozzle.rpc
import glimmer.dogfood.app.checks.secondary_nozzle.rpc
import glimmer.dogfood.app.checks.visual_home.rpc
import glimmer.dogfood.app.feeders.photon.rpc
import glimmer.dogfood.app.feeders.rpc
import glimmer.dogfood.app.feeders.strip.rpc
import glimmer.dogfood.app.flight.rpc
import glimmer.dogfood.app.flows.setup_photon_feeder.rpc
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
import glimmer.dogfood.common.rpc.meta_controller
import glimmer.dogfood.common.wizard.rpc
from glimmer.common import git, logging
from glimmer.common.geometry import Angle, Vec2, Vec3

from .collector import Collector
from .converter import Converter, Options, SimpleMapper

log = logging.named("converter")


# TODO: Eventually we should re-use rpc.Service and introspect all the controllers for their return types and
# argument types, but manually wiring this up for now isn't too bad.
SCHEMA = [
    glimmer.dogfood.app.checks.bottom_camera.rpc.Check,
    glimmer.dogfood.app.checks.mechanical_home.rpc.Check,
    glimmer.dogfood.app.checks.primary_nozzle.rpc.Check,
    glimmer.dogfood.app.checks.secondary_nozzle.rpc.Check,
    glimmer.dogfood.app.flows.setup_photon_feeder.rpc.m.Flow,
    glimmer.dogfood.app.checks.visual_home.rpc.Check,
    glimmer.dogfood.app.flight.rpc.Flight,
    glimmer.dogfood.app.job.rpc.Job,
    glimmer.dogfood.app.feeders.rpc.Feeder,
    glimmer.dogfood.app.feeders.rpc.FeedersList,
    glimmer.dogfood.app.feeders.photon.rpc.PhotonFeeder,
    glimmer.dogfood.app.feeders.photon.rpc.PhotonFeedersList,
    glimmer.dogfood.app.feeders.photon.rpc.PhotonFeedersMap,
    glimmer.dogfood.app.feeders.photon.rpc.ConfigUpdates,
    glimmer.dogfood.app.feeders.strip.rpc.StripFeeder,
    glimmer.dogfood.app.feeders.strip.rpc.StripFeedersList,
    glimmer.dogfood.app.feeders.strip.rpc.StripFeedersMap,
    glimmer.dogfood.app.projects.rpc.ProjectsList,
    glimmer.dogfood.app.preflight.boards.rpc.BoardCheck,
    glimmer.dogfood.app.preflight.boards.rpc.Check,
    glimmer.dogfood.app.preflight.feeders.rpc.Check,
    glimmer.dogfood.app.preflight.fiducial.rpc.Check,
    glimmer.dogfood.app.preflight.review.rpc.Check,
    glimmer.dogfood.app.rpc.app.AppState,
    glimmer.dogfood.app.rpc.cameraio.CameraIOState,
    glimmer.dogfood.app.settings.rpc.SettingsState,
    glimmer.dogfood.common.rpc.meta_controller.Meta,
    glimmer.dogfood.common.rpc.meta_controller.system_info.SystemInfo,
    glimmer.dogfood.app.setup_wizard.basic_settings.rpc.Check,
    glimmer.dogfood.app.setup_wizard.camera_connection.rpc.Check,
    glimmer.dogfood.app.setup_wizard.machine_connection.rpc.Check,
    glimmer.dogfood.common.wizard.rpc.Wizard,
    glimmer.dogfood.common.wizard.rpc.Step,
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
