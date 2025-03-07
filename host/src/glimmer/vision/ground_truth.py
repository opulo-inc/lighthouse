# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for testing the performance of vision algorithms against ground-truth datasets.

**Ground truth testing** is used to evaluate a detection method's performance against a known, ideal dataset. This is
useful for validating algorithms, catching regressions, and tuning algorithm parameters.

At a high level this mostly acts like a abstraction over the basic approach of
`assert method(input, *args) == expected`, just with affordances for doing so in a repeatable way and specifically for
vision algorithms. Check out the tests for a basic example.

Terminology:
- **GroundTruth** referers to an image with a known, manually determined result. It holds the input image and the ideal expected results.
- **Args** holds onto a specific set of arguments given to the method under test.
- **Result** holds onto the return value of a method under test as well as the `Args` and `GroundTruth` used.
- **score** is the evaluation of how well the method under test performed on a specific result. This should be between `0` and `1`.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Generator, Hashable, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol, SupportsFloat, override

import numpy as np
import rich.table
from rich import print

from glimmer.common import colormaps
from glimmer.common.canvas2d import Color, SupportsImageData
from glimmer.vision.image import VisionImage
from glimmer.vision.image_grid_chart import ImageGridChart


def try_all[GroundTruthT: IGroundTruth, ArgsT: IArgs, ResultT: IResult](
    *,
    try_one: Callable[[GroundTruthT, ArgsT], ResultT],
    ground_truth_set: Sequence[GroundTruthT],
    args_set: Sequence[ArgsT],
) -> ResultSet[GroundTruthT, ArgsT, ResultT]:
    """Given a ground truth set and an args set, runs the method under test against each ground truth using each of the
    arguments.
    """
    result_set = ResultSet(ground_truth_set=ground_truth_set, args_set=args_set)

    for n, item in enumerate(result_set.ground_truth_set, 1):
        print(f"* evaluating {item} ({n} / {len(result_set.ground_truth_set)})...")
        for m, a in enumerate(result_set.args_set, 1):
            print(f"  * using {a}  ({m} / {len(result_set.args_set)})... ", end="")

            result = try_one(item, a)

            print(f"score={format_score(result)}")

            result_set.add(result)

    return result_set


class IGroundTruth(Protocol):
    image: VisionImage

    @override
    def __str__(self):
        return self.image.name


@dataclass(frozen=True, slots=True, kw_only=True)
class SimpleGroundTruth[ExpectedT](IGroundTruth):
    image: VisionImage
    expected: ExpectedT


class IArgs(Protocol):
    pass


@dataclass(frozen=True, slots=True, kw_only=True)
class SimpleArgs(IArgs):
    """A simple arguments container that just has a `kwargs` field."""

    kwargs: dict[str, Any] = field(default_factory=dict)

    @override
    def __str__(self) -> str:
        # This is a "more compact" __str__ than the normal dataclass one. It essentially flattens everything into
        # k=v pairs.
        fields_as_str = []
        for field_ in dataclasses.fields(self):
            value = getattr(self, field_.name)
            match value:
                case dict():
                    kw = ",".join(f"{k}={v}" for k, v in value.items())
                    fields_as_str.append(kw)
                case _:
                    fields_as_str.append(f"{field_.name}={value}")
        return " ".join(s for s in fields_as_str if s)


class IResult[GroundTruthT: IGroundTruth, ArgsT: IArgs, ActualT: Any = Any](Protocol):
    passing_score: float
    ground_truth: GroundTruthT
    args: ArgsT
    actual: ActualT

    def key(self) -> Hashable:
        """Key used by `ResultSet` to lookup a result by a given `GroundTruth` and `Args`."""
        return (id(self.ground_truth), id(self.args))

    def score(self) -> float: ...

    def passed(self) -> bool:
        return self.score() >= self.passing_score

    def draw(self) -> SupportsImageData | None:
        return self.ground_truth.image


@dataclass(kw_only=True, slots=True, frozen=True)
class SimpleResult[GroundTruthT: IGroundTruth, ArgsT: IArgs, ActualT: Any = Any](IResult[GroundTruthT, ArgsT, ActualT]):
    """Basic result container that can be used when calculating the score is trivial and no special drawing logic is needed."""

    passing_score: float
    ground_truth: GroundTruthT
    args: ArgsT
    actual: ActualT
    score_: float

    @classmethod
    def create(
        cls, *, ground_truth: GroundTruthT, args: ArgsT, actual: ActualT, score: float, passing_score: float = 1
    ):
        return cls(
            ground_truth=ground_truth,
            args=args,
            actual=actual,
            score_=score,
            passing_score=passing_score,
        )

    @override
    def score(self) -> float:
        return self.score_


class ResultSet[GroundTruthT: IGroundTruth, ArgsT: IArgs, ResultT: IResult]:
    ground_truth_set: Sequence[GroundTruthT]
    args_set: Sequence[ArgsT]
    results: dict[Hashable, ResultT]

    def __init__(self, *, ground_truth_set: Sequence[GroundTruthT], args_set: Sequence[ArgsT]):
        super().__init__()
        self.ground_truth_set = ground_truth_set
        self.args_set = args_set
        self.results = {}

    def add(self, result: ResultT) -> None:
        self.results[result.key()] = result

    def get(self, ground_truth, args) -> ResultT:
        return self.results[(id(ground_truth), id(args))]

    def ground_truth_labels(self):
        return [f"{gt}" for gt in self.ground_truth_set]

    def args_labels(self):
        return [f"{gt}" for gt in self.args_set]

    def scores(self) -> np.ndarray:
        scores = np.array([result.score() for result in self], dtype=float)
        return scores.reshape((-1, len(self.args_set)))

    def passed(self) -> np.ndarray:
        scores = np.array([result.score() for result in self], dtype=bool)
        return scores.reshape((-1, len(self.args_set)))

    def __iter__(self) -> Generator[ResultT]:
        # NOTE: It's possible to add results out of order, so this takes care to yield results in the order that
        # corresponds to the ground_truths and args order.
        for gt in self.ground_truth_set:
            for a in self.args_set:
                yield self.get(gt, a)

    def __len__(self) -> int:
        return len(self.results)

    def rich_score_table(self) -> rich.table.Table:
        scores = self.scores()
        average_scores = np.mean(scores, axis=0)

        table = _rich_table(
            column_labels=self.args_labels(),
            row_labels=self.ground_truth_labels(),
            cells=scores,
        )

        table.add_row(end_section=True)
        table.add_row("[bold]average[/]", *(format_score(score) for score in average_scores))

        return table

    def __rich__(self):
        return self.rich_score_table()

    def grid_chart(self, *, scale=1 / 6):
        img0 = self.ground_truth_set[0].image
        src_w, src_h = img0.width, img0.height
        scaled_w, scaled_h = src_w * scale, src_h * scale

        chart = ImageGridChart(
            column_labels=["input", *self.args_labels()],
            row_labels=self.ground_truth_labels(),
            image_size=(scaled_w, scaled_h),
            gutter_size=100,
            gap=6,
        )

        for n, gt in enumerate(self.ground_truth_set):
            chart.add_image(gt.image, 0, n)
            for m, a in enumerate(self.args_set):
                result = self.get(gt, a)
                border_color = "#0F0" if result.passed() else "#F00"
                chart.add_image(
                    result.draw(),
                    m + 1,
                    n,
                    border_color=border_color,
                    border_size=3,
                )

        return chart.draw()


def _rich_table(
    *,
    column_labels: list[str],
    row_labels: list[str],
    cells: np.ndarray,
):
    table = rich.table.Table()

    table.add_column("", overflow="fold")
    for column in column_labels:
        table.add_column(f"{column}", justify="right", overflow="fold")

    for input_, row in zip(row_labels, cells, strict=True):
        table.add_row(
            input_,
            *(format_score(score) for score in row),
        )

    return table


def ground_truth_color() -> Color:
    return "#FF3333"


def score_colormap() -> list[str]:
    return colormaps.isoluminant_blue_pink()


def score_color(score: float | IResult) -> Color:
    if not isinstance(score, SupportsFloat):
        score = score.score()
    return colormaps.normalized(score_colormap(), score, vmin=1.0, vmax=0.8)


def format_score(score: float | IResult, *, rich: bool = True) -> str:
    if not isinstance(score, SupportsFloat):
        score = score.score()
    if rich:
        return f"[{score_color(score)}]{score * 100:0.0f}[/]"
    return f"{score * 100:0.0f}"
