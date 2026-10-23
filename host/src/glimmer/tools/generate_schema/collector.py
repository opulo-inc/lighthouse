# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import builtins
import inspect
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType, NoneType
from typing import Any, TypeAliasType, override

from glimmer.common import git, logging

from .annotations import Visitor

log = logging.named("collector")


@dataclass(kw_only=True, slots=True)
class Item:
    module: str
    name: str
    pytype: Any
    sourceline: int | None
    docstring: str | None

    @classmethod
    def create(cls, pytype: Any):
        module = inspect.getmodule(pytype)
        assert module is not None

        try:
            sourceline = inspect.getsourcelines(pytype)[1]
        except TypeError:
            sourceline = None

        return cls(
            module=module.__name__,
            name=pytype.__name__,
            pytype=pytype,
            sourceline=sourceline,
            docstring=None,
        )

    @override
    def __hash__(self):
        return hash((self.module, self.name))


@dataclass(kw_only=True)
class Module:
    pymodule: ModuleType
    name: str
    sourcefile: str | None
    docstring: str | None
    items: dict[str, Item] = field(default_factory=dict)

    @property
    def relative_sourcefile(self) -> str | None:
        """Returns the source file path relative to the git root, for better readability in generated code.
        If the source file is not available, returns None."""
        if self.sourcefile is None:
            return None

        return str(Path(self.sourcefile).relative_to(git.root(), walk_up=True))


@dataclass
class Collector(Visitor):
    """Collects unique, concrete types reachable from a given root type, along with their modules and source locations.
    This is used to determine which types need to be generated in TypeScript, and where to import them from."""

    items: dict[Any, Item] = field(default_factory=dict, repr=False)
    modules: dict[str, Module] = field(default_factory=dict, repr=False)

    def add_module(self, pymodule: ModuleType):
        # print("Adding module", pymodule)
        name = pymodule.__name__

        if (mod := self.modules.get(name)) is not None:
            return mod

        try:
            sourcefile = inspect.getsourcefile(pymodule)
        except TypeError:
            sourcefile = None

        docstring = pymodule.__doc__

        mod = self.modules[name] = Module(
            pymodule=pymodule,
            name=name,
            sourcefile=sourcefile,
            docstring=docstring,
        )

        return mod

    def add_item(self, pytype: Any):
        log.debug(f"adding item {pytype!r}")

        item = Item.create(pytype)
        self.items[pytype] = item

        module = inspect.getmodule(pytype)

        assert module is not None
        mod = self.add_module(module)

        if item.name in mod.items:
            msg = f"Duplicate item name {item.name} in module {module.__name__}"
            raise ValueError(msg)

        mod.items[item.name] = item

        return item

    @override
    def visit_type(self, a):
        if a in self.items:
            return

        if a in (builtins.str, builtins.int, builtins.float, builtins.bool, NoneType, builtins.dict):
            return

        # print(f"visit {a!r} {type(a)!r}")

        self.add_item(a)

    @override
    def visit_type_alias(self, a: TypeAliasType) -> None:
        if a in self.items:
            return

        self.add_item(a)  # add the alias itself as an item, so we can generate it as a separate type in TypeScript

        super().visit_type_alias(a)
