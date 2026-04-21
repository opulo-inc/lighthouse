# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import functools
import subprocess
from pathlib import Path

from glimmer import __about__


@functools.cache
def root() -> Path:
    anchor = __about__.ROOT

    for p in (anchor, *anchor.parents):
        if (p / ".git").exists():
            return p

    msg = "Could not locate git root"
    raise FileNotFoundError(msg)


def git(*args) -> str:
    """Runs `git` with the given arguments, returning the output as a string, or raising an exception if git
    returned a non-zero result."""

    result = subprocess.run(
        ["git", *args],
        cwd=root(),
        capture_output=True,
        text=True,
        check=True,
    )

    return result.stdout.strip()


def describe(
    *,
    all: bool = False,
    tags: bool = False,
    abbrev: int | None = None,
    dirty: bool = False,
    always: bool = False,
    long: bool = False,
) -> str:
    """git-describe - Give an object a human readable name based on an available ref

    See: https://git-scm.com/docs/git-describe
    """

    args = filter(
        None,
        [
            "describe",
            "--all" if all else None,
            "--tags" if tags else None,
            f"--abbrev={abbrev}" if abbrev is not None else None,
            "--dirty" if dirty else None,
            "--always" if always else None,
            "--long" if long else None,
        ],
    )

    return git(*args)
