# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from ulid import ULID

import glimmer.dogfood.app.flight.rpc
import glimmer.dogfood.app.job.rpc
import glimmer.dogfood.app.jobs.rpc
import glimmer.dogfood.app.preflight.boards.rpc
import glimmer.dogfood.app.preflight.bottom_camera.rpc
import glimmer.dogfood.app.preflight.feeders.rpc
import glimmer.dogfood.app.preflight.fiducial.rpc
import glimmer.dogfood.app.preflight.mechanical_home.rpc
import glimmer.dogfood.app.preflight.primary_nozzle.rpc
import glimmer.dogfood.app.preflight.review.rpc
import glimmer.dogfood.app.preflight.rpc
import glimmer.dogfood.app.preflight.secondary_nozzle.rpc
import glimmer.dogfood.app.preflight.visual_home.rpc
import glimmer.dogfood.app.rpc.app
import glimmer.dogfood.app.rpc.cameraio
import glimmer.dogfood.app.settings.rpc
import glimmer.dogfood.common.rpc.meta_controller
from glimmer.common import git, logging
from glimmer.common.geometry import Angle, Vec2, Vec3

from .collector import Collector
from .converter import Converter, Options, SimpleMapper

log = logging.named("converter")


# TODO: Eventually we should re-use rpc.Service and introspect all the controllers for their return types and
# argument types, but manually wiring this up for now isn't too bad.
SCHEMA = [
    glimmer.dogfood.app.flight.rpc.Flight,
    glimmer.dogfood.app.job.rpc.Job,
    glimmer.dogfood.app.jobs.rpc.JobList,
    glimmer.dogfood.app.preflight.boards.rpc.BoardCheck,
    glimmer.dogfood.app.preflight.boards.rpc.Check,
    glimmer.dogfood.app.preflight.bottom_camera.rpc.Check,
    glimmer.dogfood.app.preflight.feeders.rpc.Check,
    glimmer.dogfood.app.preflight.fiducial.rpc.Check,
    glimmer.dogfood.app.preflight.mechanical_home.rpc.Check,
    glimmer.dogfood.app.preflight.primary_nozzle.rpc.Check,
    glimmer.dogfood.app.preflight.review.rpc.Check,
    glimmer.dogfood.app.preflight.rpc.Preflight,
    glimmer.dogfood.app.preflight.secondary_nozzle.rpc.Check,
    glimmer.dogfood.app.preflight.visual_home.rpc.Check,
    glimmer.dogfood.app.rpc.app.AppState,
    glimmer.dogfood.app.rpc.cameraio.CameraIOState,
    glimmer.dogfood.app.settings.rpc.SaveResponse,
    glimmer.dogfood.common.rpc.meta_controller.Meta,
    glimmer.dogfood.common.rpc.meta_controller.system_info.SystemInfo,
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
