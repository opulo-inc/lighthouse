# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from glimmer.common import logging
from glimmer.common.result import Err, Ok, Result

from . import schema

log = logging.named("loader")


class LoadError(Exception):
    def __init__(self, message: str, cause: Exception | None = None):
        if cause is not None:
            message = f"{message}: {cause}"
        super().__init__(message)
        self.__cause__ = cause


@dataclass(kw_only=True, slots=True)
class Config:
    root: Path
    machine: schema.Machine | None = None
    boards: dict[str, schema.Board] = field(default_factory=dict)
    jobs: dict[str, schema.Job] = field(default_factory=dict)
    parts: dict[str, schema.Part] = field(default_factory=dict)
    packages: dict[str, schema.Package] = field(default_factory=dict)


def load(root: Path) -> Result[Config]:
    if not root.is_dir():
        return Err(LoadError(f"expected {root} to be a directory"))

    config = Config(root=root)

    for path in root.glob("*.xml"):
        match path.suffixes[-2:]:
            case [".xml"] if path.stem == "machine":
                match schema.load_machine(path):
                    case Ok(machine):
                        log.debug(f"loaded machine from {path!s}")
                        config.machine = machine
                    case Err() as err:
                        return err
            case [".xml"] if path.stem == "parts":
                match schema.load_parts(path):
                    case Ok(parts):
                        log.debug(f"loaded parts from {path!s}")
                        config.parts = parts.parts
                    case Err() as err:
                        return err
            case [".xml"] if path.stem == "packages":
                match schema.load_packages(path):
                    case Ok(packages):
                        log.debug(f"loaded packages from {path!s}")
                        config.packages = packages.packages
                    case Err() as err:
                        return err
            case [".board", ".xml"]:
                match schema.load_board(path):
                    case Ok(board):
                        log.debug(f"loaded board from {path!s}")
                        config.boards[path.name] = board
                    case Err() as err:
                        return err
            case [".job", ".xml"]:
                match schema.load_job(path):
                    case Ok(board):
                        log.debug(f"loaded job from {path!s}")
                        config.jobs[path.name] = board
                    case Err() as err:
                        return err
            case _:
                # Unrecognized file, ignore it.
                log.warn(f"skipping unknown file {path!s}")
                continue

    return Ok(config)
