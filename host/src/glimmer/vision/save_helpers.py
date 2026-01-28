# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from pathlib import Path

from ulid import ULID

from glimmer.common import canvas2d, logging
from glimmer.common.pathlib_ext import UniquePath


def make_unique_filename(
    path: canvas2d.FSPathLike | UniquePath, *, unique: bool | ULID = True, number: int | None = None
) -> Path | UniquePath:
    if not isinstance(path, UniquePath):
        path = Path(path)

    if number is not None:
        path = path.with_stem(f"{path.stem}-{number:02d}")

    if unique:
        return UniquePath.create(path)

    return path


def log_image_save(path):
    logging.info(f"image saved to {path}", prefix="vision")
