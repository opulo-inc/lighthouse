# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import contextlib
from pathlib import Path


def prune(
    *,
    parent: Path,
    glob: str,
    retain: int,
) -> int | None:
    """Prunes files matching `glob` in the given `parent`, retaining the most recent `retain` files.

    Assumes that the filesnames are ULIDs, which are lexicographically sortable by creation time.
    """
    if not parent.exists():
        return None

    items = sorted(
        parent.glob(glob),
        key=lambda p: p.name,
        reverse=True,
    )

    if len(items) <= retain:
        return 0

    to_prune = items[retain:]

    for path in to_prune:
        with contextlib.suppress(FileNotFoundError):
            path.unlink()

    return len(to_prune)
