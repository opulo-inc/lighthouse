# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import argparse
import sys
from pathlib import Path

from glimmer.common import logging
from glimmer.common.result import Err, Ok

from . import exporter, importer, openpnp

log = logging.named("main")


def main():
    parser = argparse.ArgumentParser(
        description="Converts openpnp configuration xml to Glimmer toml",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    parser.add_argument(
        "path",
        help="Path to the directory containing openpnp's configuration files",
        type=Path,
    )

    parser.add_argument(
        "--destination",
        "--dest",
        "-d",
        help="Path to the directory where the converted configuration should be saved. Defaults to the current working directory.",
        type=Path,
        default=Path.cwd(),
    )

    args = parser.parse_args()
    src_path: Path = args.path
    dst_path: Path = args.destination

    log.debug(f"loading openpnp config from {src_path}")

    match openpnp.load(src_path):
        case Err(err):
            log.error(f"failed to load openpnp configuration from {src_path}: {err}")
            return 1
        case Ok(config):
            pass

    imp = importer.Importer(config)

    if config.machine is not None:
        log.debug("found machine.xml, converting to settings.toml")
        match imp.settings():
            case Err(err):
                log.error(f"failed to import machine.xml: {err}")
                return 1
            case Ok(settings):
                pass

        exporter.save_settings(dst_path / "settings.toml", settings)
        log.success("created settings.toml")

    if config.jobs:
        match imp.project():
            case Err(err):
                log.error(f"failed to import job file: {err}")
                return 1
            case Ok(project):
                pass

        exporter.save_project(dst_path / "project.toml", project)
        log.success("created project.toml")

    log.success(
        f"converted files have been saved to {dst_path}.\nThese must be copied to ~/.config/glimmer/beta on the Raspberry Pi"
    )

    log.warning("""\
Review project.toml and settings.toml before using them!

Double check these settings:
- `pnp.workplane_z` should be set to where the nozzle just touches the surface of the datum board, this is typically around 5 mm.
- `pnp.bottom_camera.focal_plane_z` should be 31.5 mm for v3 and ~5 mm for v4

Finalize project.toml:
- Feeders need to be updated with part, feed distance, and rotation.
- Parts need to have nozzles assigned (all parts are assigned to the left nozzle by default).

This importer has limited support for:
- Part and fiducial sizes, as these are not readily available in the OpenPnP configuration.\
 The importer will attempt to use the package dimensions or the bounding box of package pads.\
 These dimensions are used for part detection and do not have to be very accurate.
- Part height: The importer will attempt to read the part height from the OpenPnP configuration, but this is often not set.\
 This value is important for picking parts that are thicker than about 0.5 mm.
""")

    log.success("all done!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
