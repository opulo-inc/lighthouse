# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import math
from dataclasses import dataclass

from .logger import logger


@dataclass
class SomeClass:
    x: int
    y: str


log = logger()
log2 = logger("prefixed")


def exception_and_stack(value):
    try:
        d = {"x": value}
        print(SomeClass(d["y"], "foo"))
    except Exception:
        log2.exception("poor me")
    log2.trace("all better now!")


def nested():
    value = 42
    exception_and_stack(value)


def main():
    log.debug(
        "debugging is hard", a_list=[1, 2, 3], a_str="hello!", a_bool=True, a_bool_2=False, a_none=None, pi=math.pi
    )
    log.info("informative!", some_key="some_value")
    log.info("What about\nmultiple lines???", some_key="some_value")
    log.info("omg", a_dict={"a": 42, "b": "foo"})
    log.warning("uh-uh!")
    log.error("wtf", what=SomeClass(x=1, y="z"))
    log.success("yay!")

    nested()

    log2.success("this is [bold]incoming[/]!", icon="🡰")
    log2.success("this is [italic]outgoing[/]!", icon="🡲")


main()
