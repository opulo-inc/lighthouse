# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""
String case utilities

Refs:
- https://caseutil.readthedocs.io/en/latest
"""

import re

_simple_expr = re.compile(r"(_|\W)+")
_case_expr = re.compile(r"(?P<pre>[a-z][0-9]*)(?P<post>[A-Z])")
_repeated_case_expr = re.compile(r"(?P<pre>[A-Z][0-9]*)(?P<post>[A-Z][0-9]*[a-z])")


def tokenize(text: str) -> list[str]:
    values = _simple_expr.sub(" ", text)
    values = _case_expr.sub(r"\g<pre> \g<post>", values)
    values = _repeated_case_expr.sub(r"\g<pre> \g<post>", values)
    return values.strip().split(" ")


def to_snake_case(text: str) -> str:
    return "_".join(token.lower() for token in tokenize(text))


def to_camel_case(text: str) -> str:
    return "".join(token.title() for token in tokenize(text))


def to_lower_camel_case(text: str) -> str:
    upper_camel = to_camel_case(text)
    return upper_camel[0].lower() + upper_camel[1:] if upper_camel else ""


def to_sentence_case(text: str) -> str:
    first, *rest = tokenize(text)
    return " ".join((first.capitalize(), *(token.lower() for token in rest)))
