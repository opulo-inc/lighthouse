# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import builtins
import collections.abc
import inspect
from copy import replace
from dataclasses import dataclass, field
from types import GenericAlias, ModuleType
from typing import Any, TypeAliasType, override

from .annotations import Visitor
from .collector import Collector as TypesCollector
from .collector import Item, Module


@dataclass(kw_only=True, slots=True, frozen=True, eq=True)
class Import:
    pytype: Any
    module: str
    name: str
    alias: str | None

    @classmethod
    def create(cls, item: Item):
        return Import(
            pytype=item.pytype,
            module=item.module,
            name=item.name,
            alias=None,
        )

    @property
    def name_or_alias(self) -> str:
        return self.alias or self.name

    def as_disambiguated(self):
        module_stem = self.module.rsplit(".", 1)[-1]
        alias = f"{module_stem.title()}{self.name}"
        return replace(self, alias=alias)


@dataclass
class Collector:
    """Given a single module, this collector is responsible for determining which types need to be imported from other
    modules, and how to import them."""

    types: TypesCollector
    module: Module

    ignored: set[type | ModuleType] = field(default_factory=lambda: {collections.abc, builtins})

    imports: dict[str, Import] = field(default_factory=dict, init=False, repr=False)
    names: dict[Any, str] = field(default_factory=dict, init=False, repr=False)

    _used_names: set[str] = field(default_factory=set, init=False, repr=False)

    def __post_init__(self):
        # Do a first pass to reserve top-level names from the module, so that imported names will be disambiguated if
        # they conflict.
        for item in self.module.items.values():
            self._used_names.add(item.name)

        visitor = _ImportVisitor(collector=self)

        for item in self.module.items.values():
            visitor.visit(item.pytype)

    def lookup(self, pytype: Any) -> str:
        return self.names.get(pytype, None) or pytype.__name__

    def sorted(self) -> list[Import]:
        return sorted(self.imports.values(), key=lambda imp: (imp.module, imp.name_or_alias))

    def add_import(self, item: Item):
        import_ = Import.create(item)

        # We keep a list of used names separately from the imports dict to make it so that if more than one item shares
        # the same name, they'll *all* have disambiguated names. Without it, the first one would keep the original,
        # ambiguous name.

        if import_.name in self._used_names:
            existing = self.imports.get(import_.name_or_alias)

            if existing == import_:
                return

            if existing is not None:
                self._rename_import(existing)

            import_ = import_.as_disambiguated()

        self._used_names.add(import_.name)

        self.imports[import_.name_or_alias] = import_
        self.names[item.pytype] = import_.name_or_alias

    def _rename_import(self, import_: Import):
        self.imports.pop(import_.name_or_alias, None)

        renamed = import_.as_disambiguated()

        self._used_names.add(renamed.name)
        self.imports[renamed.name_or_alias] = renamed
        self.names[renamed.pytype] = renamed.name_or_alias


@dataclass
class _ImportVisitor(Visitor):
    """Visitor to walk through type annotations on the module's structs and type aliases to collect referenced types
    that need to be imported.

    NOTE: This is currently a little overzealous and will collect transitive references, but generally it's fine,
    all of these are type definitions and shouldn't impact the size of our final code.
    """

    collector: Collector

    @override
    def visit_type(self, a: type | TypeAliasType | GenericAlias):
        item = self.collector.types.items.get(a)

        # print("visiting type", a, "item", item)

        if not item:
            # print(f"no item for {a!r} of type {type(a)!r}")
            return

        # No need to import from the current module.
        if item.module == self.collector.module.name:
            # print("skipping import for item in same module", item)
            return

        if item.pytype in self.collector.ignored:
            # print("skipping import for ignored type", item)
            return

        if inspect.getmodule(item.pytype) in self.collector.ignored:
            # print("skipping import for type from ignored module", item)
            return

        self.collector.add_import(item)

    @override
    def visit_type_alias(self, a) -> None:
        # Add the alias itself as an import.
        self.visit_type(a)

        super().visit_type_alias(a)
