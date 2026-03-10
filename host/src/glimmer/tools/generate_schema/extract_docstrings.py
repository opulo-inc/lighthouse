# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import ast
import inspect
from typing import Any, override

"""Field docstring extraction

Adapted from https://github.com/pydantic/pydantic/blob/938e81de2100b278f835d6e054bb7ecd58bcaff0/pydantic/_internal/_docs_extraction.py
"""


def extract_docstrings(cls: type[Any]) -> dict[str, str]:
    try:
        source, _ = inspect.getsourcelines(cls)
    except OSError:  # pragma: no cover
        return {}

    source = "".join(source)

    visitor = _Visitor()
    visitor.visit(ast.parse(source))
    return visitor.attrs


class _Visitor(ast.NodeVisitor):
    def __init__(self) -> None:
        super().__init__()

        self.target: str | None = None
        self.attrs: dict[str, str] = {}
        self.previous_node_type: type[ast.AST] | None = None

    @override
    def visit(self, node: ast.AST) -> Any:
        node_result = super().visit(node)
        self.previous_node_type = type(node)
        return node_result

    @override
    def visit_AnnAssign(self, node: ast.AnnAssign) -> Any:
        if isinstance(node.target, ast.Name):
            self.target = node.target.id

    @override
    def visit_Expr(self, node: ast.Expr) -> Any:
        if (
            isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
            and self.previous_node_type is ast.AnnAssign
        ):
            docstring = inspect.cleandoc(node.value.value)

            if self.target:
                self.attrs[self.target] = docstring

            self.target = None
