# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for testing the performance of vision algorithms against ground-truth datasets.

**Ground truth testing** is used to evaluate a detection method's performance against a known, ideal dataset. This is
useful for validating algorithms, catching regressions, and tuning algorithm parameters.

At a high level this mostly acts like a abstraction over the basic approach of `assert method(input) == expected`,
just with affordances for doing so in a repeatable way and specifically for vision algorithms. Check out the tests for
a basic example.

Terminology:
- **GroundTruth** referers to an image with a known, manually determined result. It holds the input image and the ideal
  expected results.
- **Input** gathers a `GroundTruth` and any arguments to give to a method under test.
- **Result** holds onto the return value of a method under test as well as the `Input` used. Specialized subclasses
  use the return value and the `GroundTruth`'s expected value to calculate a score.
- **score** is the evaluation of how well the method under test performed on a specific result. This should be between
  `0` and `1`.
"""

from __future__ import annotations

from collections.abc import Callable, Generator, Hashable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol, SupportsFloat, override

import numpy as np
import rich.table
from rich import print

from glimmer.common import colormaps, itertools_ext
from glimmer.common.canvas2d import Canvas, Color, IImageBitmap, SupportsImageData
from glimmer.vision import Annotator, ImageGridChart, VisionImage, filters


def try_all[InputT: IInput, ResultT: IResult](
    *,
    try_one: Callable[[InputT], ResultT],
    inputs: Iterable[InputT],
) -> ResultSet[InputT, ResultT]:
    """Evaluate a method under test on a set of inputs and gather the results into a `ResultSet`."""
    input_list = list(inputs)
    result_set = ResultSet(inputs=input_list)

    for n, input in enumerate(inputs, 1):
        print(f"* evaluating {input} ({n} / {len(input_list)})...", end="")

        result = try_one(input)

        print(f"score={format_score(result)}")
        result_set.add(result)

    return result_set


class IGroundTruth[ExpectedT](Protocol):
    image: VisionImage
    expected: ExpectedT

    @override
    def __str__(self) -> str:
        return self.image.name


@dataclass(frozen=True, slots=True, kw_only=True)
class SimpleGroundTruth[ExpectedT](IGroundTruth):
    """Basic ground truth container that can be used when the only data needed is the expected value."""

    image: VisionImage
    expected: ExpectedT


class IInput[GroundTruthT: IGroundTruth](Protocol):
    ground_truth: GroundTruthT

    @override
    def __str__(self):
        return f"{self.ground_truth}"


@dataclass(frozen=True, slots=True, kw_only=True)
class SimpleInput[GroundTruthT: IGroundTruth](IInput[GroundTruthT]):
    """Basic input container that can be used when no additional arguments need to be passed to the method under test."""

    ground_truth: GroundTruthT


@dataclass(frozen=True, slots=True, kw_only=True)
class SimpleInputWithArgs[GroundTruthT: IGroundTruth, ArgsT: Any = dict[str, Any]](IInput[GroundTruthT]):
    """Basic input container that can be used when additional arguments need to be passed to the method under test."""

    ground_truth: GroundTruthT
    args: ArgsT

    @override
    def __str__(self):
        return f"{self.ground_truth} with {self.args}"


class IResult[InputT: IInput, ActualT: Any = Any](Protocol):
    """A result from a method under test. Subclasses should implement `score`."""

    passing_score: float
    input: InputT
    actual: ActualT

    def score(self) -> float: ...

    def passed(self) -> bool:
        return self.score() >= self.passing_score

    def draw(self) -> SupportsImageData | None:
        return self.input.ground_truth.image


@dataclass(kw_only=True, slots=True, frozen=True)
class SimpleResult[InputT: IInput, ActualT: Any = Any](IResult[InputT, ActualT]):
    """Basic result container that can be used when calculating the score is trivially calculated ahead of time and no
    special drawing logic is needed."""

    passing_score: float = 1
    input: InputT
    actual: ActualT
    score_: float

    @classmethod
    def create(cls, *, input: InputT, actual: ActualT, score: float, passing_score: float = 1):
        return cls(
            input=input,
            actual=actual,
            score_=score,
            passing_score=passing_score,
        )

    @override
    def score(self) -> float:
        return self.score_


@dataclass(slots=True, kw_only=True, frozen=True)
class ResultSet[InputT: IInput, ResultT: IResult]:
    """A collection of results from a method under test. This is used to gather and display the results from a series
    of test runs."""

    inputs: Sequence[InputT]
    results: dict[Hashable, ResultT] = field(default_factory=dict, init=False)

    def add(self, result: ResultT) -> None:
        self.results[id(result.input)] = result

    def get(self, input_: InputT) -> ResultT:
        return self.results[id(input_)]

    def labels(self):
        for input_ in self.inputs:
            yield str(input_)

    def scores(self) -> np.ndarray:
        return np.array([result.score() for result in self], dtype=float)

    def passed(self) -> np.ndarray:
        return np.array([result.passed() for result in self], dtype=bool)

    def __iter__(self) -> Generator[ResultT]:
        # NOTE: It's possible to add results out of order, so this takes care to yield results in the order that
        # corresponds to the inputs order.
        for input_ in self.inputs:
            yield self.get(input_)

    def __len__(self) -> int:
        return len(self.results)

    def __rich__(self):
        return self.rich_score_table()

    def rich_score_table(self) -> rich.table.Table:
        scores = self.scores()
        average_score = np.mean(scores, axis=0)

        table = _rich_table(
            column_labels=["score"],
            row_labels=list(self.labels()),
            cells=np.array([[format_score(score)] for score in scores], dtype=str),
        )
        table.add_row(end_section=True)
        table.add_row("[bold]average[/]", format_score(average_score))

        return table

    def grid_chart(self, *, scale=1 / 6):
        img0 = self.inputs[0].ground_truth.image
        src_w, src_h = img0.width, img0.height
        scaled_w, scaled_h = src_w * scale, src_h * scale

        row_labels = list(self.labels())

        chart = ImageGridChart(
            columns=2,
            column_labels=["input", "result"],
            rows=len(row_labels),
            row_labels=row_labels,
            cell_size=(scaled_w, scaled_h),
            border_size=3,
        )

        for n, input_ in enumerate(self.inputs):
            chart.draw_cell(0, n, image=input_.ground_truth.image)
            result = self.get(input_)

            border_color = "#0F0" if result.passed() else "#F00"
            chart.draw_cell(
                1,
                n,
                image=result.draw(),
                border_color=border_color,
            )
        return chart.draw()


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


@dataclass(slots=True, kw_only=True, frozen=True)
class InputSet2D[InputT: IInput]:
    """A set of inputs organized in rows and columns.

    This is useful when testing a set of images against varying parameters or when dealing with image sets that lend
    themselves to grid-like structure.

    This provides some extra visualization methods that are useful for introspecting inputs before running the method
    under test.
    """

    rows: list[str]
    columns: list[str]
    inputs: dict[tuple[str, str], InputT]

    @classmethod
    def create(cls, inputs: dict[tuple[str, str], InputT]):
        rows, columns = itertools_ext.extract_axes(inputs)
        return cls(
            rows=list(rows),
            columns=list(columns),
            inputs=inputs,
        )

    @classmethod
    def create_from[RowT, ColumnT](
        cls,
        rows: dict[str, RowT],
        columns: dict[str, ColumnT],
        callback: Callable[[RowT, ColumnT], InputT],
    ):
        rows_keys = list(rows.keys())
        columns_keys = list(columns.keys())
        inputs = {}

        for row_name, row_value in rows.items():
            for column_name, column_value in columns.items():
                inputs[(row_name, column_name)] = callback(row_value, column_value)

        return cls(rows=rows_keys, columns=columns_keys, inputs=inputs)

    def get(self, row, column) -> InputT | None:
        return self.inputs.get((row, column))

    def grid_chart(self, *, scale: float = 1 / 6) -> Canvas:
        chart = _create_grid_chart(
            img0=_first_image_in_inputs(self.inputs),
            rows=self.rows,
            columns=self.columns,
            scale=scale,
        )

        for x, y, input_ in self.xy_inputs():
            if input_ is None:
                continue
            chart.draw_cell(x, y, image=input_.ground_truth.image)

        return chart.draw()

    def histogram_grid_chart(self, *, scale: float = 1 / 6, bins: int = 32) -> Canvas:
        chart = _create_grid_chart(
            img0=_first_image_in_inputs(self.inputs),
            rows=self.rows,
            columns=self.columns,
            scale=scale,
        )

        for x, y, input_ in self.xy_inputs():
            if input_ is None:
                continue
            image = input_.ground_truth.image
            ann = Annotator.create(width=image.width, height=image.height)
            ann.draw_histogram(filters.histogram(image, bins=bins))
            chart.draw_cell(x, y, image=ann)

        return chart.draw()

    def __iter__(self) -> Generator[InputT]:
        yield from self.inputs.values()

    def __len__(self) -> int:
        return len(self.inputs)

    def xy_inputs(self) -> Generator[tuple[int, int, InputT | None]]:
        """Yields (x, y, input) for each x in len(columns), y in len(rows), and inputs in the set.

        If no input is assigned to a given row and column, it will yield `None` for that input.
        """
        for x, column in enumerate(self.columns):
            for y, row in enumerate(self.rows):
                input_ = self.get(row, column)
                yield x, y, input_


@dataclass(slots=True, kw_only=True, frozen=True)
class ResultSet2D[InputT: IInput, ResultT: IResult]:
    """A set of results organized in rows and columns, corresponding to an `InputSet2D`.

    This extends `ResultSet` and provides extra visualization methods that coorespond to the same methods on
    `InputSet2D`.
    """

    rows: list[str]
    columns: list[str]
    inputs: dict[tuple[str, str], InputT]
    results: ResultSet[InputT, ResultT]

    @classmethod
    def create(cls, inputs: InputSet2D[InputT] | dict[tuple[str, str], InputT], results: ResultSet[InputT, ResultT]):
        if isinstance(inputs, InputSet2D):
            rows = inputs.rows
            columns = inputs.columns
            inputs = inputs.inputs
        else:
            rows, columns = itertools_ext.extract_axes(inputs)

        return cls(
            rows=list(rows),
            columns=list(columns),
            inputs=inputs,
            results=results,
        )

    def get(self, row, column) -> ResultT | None:
        input = self.inputs.get((row, column))
        if input is None:
            return None
        return self.results.get(input)

    def __iter__(self) -> Generator[ResultT]:
        # NOTE: It's possible to add results out of order, so this takes care to yield results in the order that
        # corresponds to the row and column order.
        for row in self.rows:
            for column in self.columns:
                item = self.get(row, column)
                if item is None:
                    continue
                yield item

    def __len__(self) -> int:
        return len(self.results)

    def __rich__(self):
        return self.rich_score_table()

    def xy_results(self) -> Generator[tuple[int, int, ResultT | None]]:
        """Yields (x, y, result) for each x in len(columns), y in len(rows), and results in the set.

        If no result is assigned to a given row and column, it will yield `None` for that result.
        """
        for x, column in enumerate(self.columns):
            for y, row in enumerate(self.rows):
                result = self.get(row, column)
                yield x, y, result

    def scores(self) -> np.ndarray:
        arr = np.zeros(shape=(len(self.rows), len(self.columns)))
        for x, y, result in self.xy_results():
            if result is None:
                continue
            arr[y][x] = result.score()
        return arr

    def rich_score_table(self) -> rich.table.Table:
        scores = self.scores()
        formatted_scores = np.array([format_score(s) for s in scores.flat]).reshape(scores.shape)
        average_scores = np.mean(scores, axis=0)
        formatted_average_scores = [format_score(s) for s in average_scores]

        table = _rich_table(
            column_labels=self.columns,
            row_labels=self.rows,
            cells=formatted_scores,
        )
        table.add_row(end_section=True)
        table.add_row("[bold]average[/]", *formatted_average_scores)

        return table

    def grid_chart(self, *, scale: float = 1 / 6) -> Canvas:
        chart = _create_grid_chart(
            img0=_first_image_in_inputs(self.inputs),
            rows=self.rows,
            columns=self.columns,
            scale=scale,
        )

        for x, y, result in self.xy_results():
            if result is not None:
                result_img = result.draw()
            else:
                result_img = None

            score = result.score() if result else 0
            border_color = "#0F0" if score >= 0.95 else "#F00"
            score_color_ = score_color(score)

            chart.draw_cell(
                x,
                y,
                image=result_img,
                label=f"score={score * 100:0.0f}",
                label_color=score_color_,
                border_color=border_color,
            )

        return chart.draw()


def _first_image_in_inputs(inputs: Iterable[IInput] | Mapping[Any, IInput]) -> VisionImage:
    if isinstance(inputs, Mapping):
        inputs = inputs.values()
    return itertools_ext.first(inputs).ground_truth.image


def _create_grid_chart(*, img0: IImageBitmap, rows: list, columns: list, scale: float = 1 / 6):
    src_w, src_h = img0.width, img0.height
    scaled_w, scaled_h = src_w * scale, src_h * scale
    return ImageGridChart(
        rows=len(rows),
        columns=len(columns),
        column_labels=columns,
        row_labels=rows,
        cell_size=(scaled_w, scaled_h),
        cell_have_labels=True,
        gap=8,
        border_size=3,
    )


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
            *row,
        )

    return table
