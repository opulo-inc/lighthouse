# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import argparse
import sys
from pathlib import Path

from rich import print

from glimmer.common import logging
from glimmer.common.result import Err, Ok, is_err

from . import exporter, importer

log = logging.named("main")


def main():
    parser = argparse.ArgumentParser(
        description="Convert OpenPnP configuration",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    parser.add_argument(
        "path",
        help="Path to the directory containing OpenPnP's configuration files",
        type=Path,
    )

    args = parser.parse_args()

    files = importer.Files()

    if is_err(err := files.load(args.path)):
        log.error(f"Failed to load OpenPnP configuration from {args.path}: {err}")
        return 1

    match importer.settings_from_machine(files.machine):
        case Err(err):
            log.error(f"Failed to convert OpenPnP configuration: {err}")
            return 1
        case Ok(settings):
            pass

    exporter.settings_to_file("settings.toml", settings)

    log.success("All done!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
