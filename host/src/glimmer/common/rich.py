# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for interacting with Rich."""

import rich.pretty


def rich_repr_as_repr(self):
    """Convenience helper to use __rich_repr__ for plaintext __repr__ as well."""
    return rich.pretty.pretty_repr(self)
