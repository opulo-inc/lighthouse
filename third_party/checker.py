# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Checks all directories for a THIRD_PARTY file."""

import pathlib
import sys

HERE = pathlib.Path(__file__).parent
status = 0

for path in HERE.iterdir():
    if not path.is_dir():
        continue

    third_party_file = path / "THIRD_PARTY"

    if not third_party_file.exists():
        print(f"./{path.relative_to(HERE.parent)} does not have a THIRD_PARTY file.", file=sys.stderr)
        status = 1

sys.exit(status)
