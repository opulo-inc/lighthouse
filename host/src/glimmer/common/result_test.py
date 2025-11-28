# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import Any

from pydantic import TypeAdapter

from .result import Err, Ok, Result


def test_pydantic():
    adapter = TypeAdapter(Result[Any, Any])

    assert adapter.dump_json(Ok(42)) == b'{"value":42}'
    assert adapter.dump_json(Err("oh no")) == b'{"error":"oh no"}'
