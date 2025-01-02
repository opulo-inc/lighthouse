# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Provides quick access to dataset files.

Datasets are currently stored in the project's top-level `dataset` directory, though that may change in the future- if
managing the dataset within the same repo with git-lfs proves to be too painful, we may split it into its own repository
or move it to Digitalocean storage.
"""

from pathlib import Path

from glimmer.common.canvas2d import ImageBitmap


def _find_git_root() -> Path:
    for p in Path().absolute().parents:
        if (p / ".git").exists():
            return p

    msg = "Could not locate git root"
    raise FileNotFoundError(msg)


_ROOT_PATH = _find_git_root()
_DATASETS_PATH = _ROOT_PATH / "datasets"


def resolve(name: str) -> Path:
    p = _DATASETS_PATH / name

    if not p.exists():
        msg = f"{p}"
        raise FileNotFoundError(msg)

    return p


def read_image(path_: str):
    return ImageBitmap.load(resolve(path_))
