# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import argparse
import sys
from pathlib import Path

from glimmer.common import logging
from glimmer.common.result import Err, Ok, is_err

from . import exporter, importer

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

    log.debug(f"loading files from {src_path}")

    files = importer.Files()
    if is_err(err := files.load(src_path)):
        log.error(f"failed to load openpnp configuration from {src_path}: {err.error}")
        return 1

    if files.machine is not None:
        log.debug("found machine.xml, converting to settings.toml")
        match importer.settings_from_machine(files.machine):
            case Err(err):
                log.error(f"failed to import machine.xml: {err}")
                return 1
            case Ok(settings):
                pass

        exporter.settings_to_file("settings.toml", settings)
        log.success("created settings.toml")

    log.success(
        f"converted files have been saved to {dst_path}. You can use them by copying them to ~/.config/glimmer/dogfood on the Raspberry Pi"
    )
    log.success("all done!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
