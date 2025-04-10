# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Basic helpers for creating and working with `Result`/`Failure` dataclasses returned by detection methods."""

from dataclasses import dataclass
from typing import ClassVar, Literal, Protocol, TypeIs

from glimmer.vision import ImageGridChart, VisionImage


@dataclass(kw_only=True)
class BaseResultOrFailure:
    image: VisionImage

    def create_timeline_chart(self, *, include_annotations: bool = True) -> ImageGridChart:
        if include_annotations and hasattr(self, "create_annotations"):
            self.create_annotations()  # type: ignore

        return self.image.timeline.create_chart()


@dataclass(kw_only=True)
class BaseResult(BaseResultOrFailure):
    is_success: ClassVar[Literal[True]] = True


@dataclass(kw_only=True)
class BaseFailure(BaseResultOrFailure):
    is_success: ClassVar[Literal[False]] = False


class IsSuccess(Protocol):
    is_success: ClassVar[Literal[True]] = True


class IsFailure(Protocol):
    is_success: ClassVar[Literal[False]] = False


def is_failure[FailureT: IsFailure](obj: IsSuccess | FailureT) -> TypeIs[FailureT]:
    return not obj.is_success


def is_success[SuccessT: IsSuccess](obj: SuccessT | IsFailure) -> TypeIs[SuccessT]:
    return obj.is_success


def raise_if_failure[SuccessT: IsSuccess](obj: SuccessT | IsFailure, err: Exception) -> SuccessT:
    if is_success(obj):
        return obj
    raise err
