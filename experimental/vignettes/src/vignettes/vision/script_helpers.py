# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for dynamically loading and executing scripts"""

import importlib
import importlib.util
import inspect
from collections.abc import Callable
from os import PathLike
from pathlib import Path
from types import ModuleType


def load_script_from_string(source_code: str) -> ModuleType:
    """
    Dynamically loads Python code to a module given its sourcecode as a string
    """
    spec = importlib.util.spec_from_loader("__livecode__", loader=None)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    exec(source_code, module.__dict__)
    return module


def load_script_from_file(path: PathLike | str) -> ModuleType:
    """Dynamically loads Python code from a file."""
    return load_script_from_string(Path(path).read_text())


def first_function(m: ModuleType) -> Callable:
    """Returns the first non-private function defined in a module."""
    for k in dir(m):
        if k.startswith("_"):
            continue
        v = getattr(m, k)
        if inspect.isfunction(v):
            return v
    msg = "No function defined"
    raise ValueError(msg)
