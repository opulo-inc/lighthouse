# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pyinstrument
import pytest

from glimmer.common import resources


def pytest_addoption(parser):
    group = parser.getgroup("benchmark", "benchmark/profiling options")
    group.addoption(
        "--benchmarks",
        action="store_true",
        default=False,
        help="Enables benchmark tests to run. These are skipped by default because they're intentionally resource heavy.",
    )


@pytest.fixture(autouse=True, scope="package")
def skip_benchmarks(request: pytest.FixtureRequest):
    if not request.config.getoption("--benchmarks", default=False):
        pytest.skip("use --benchmarks")


@pytest.fixture
def profiles_directory(request: pytest.FixtureRequest) -> Path:
    destination = resources.resources_path("profiles", anchor=request.module)
    destination.mkdir(parents=True, exist_ok=True)
    return destination


@pytest.fixture
def profile(
    profiles_directory: Path,
    request: pytest.FixtureRequest,
    record_property,
) -> Generator[pyinstrument.Profiler]:
    destination = profiles_directory / f"{request.node.name}.html"
    profiler = pyinstrument.Profiler()
    profiler.start()

    yield profiler

    session = profiler.stop()
    profiler.write_html(destination)

    record_property("profile_html", destination)
    record_property("profile_duration", session.duration)


def pytest_terminal_summary(terminalreporter: pytest.TerminalReporter, exitstatus, config: pytest.Config):
    if not config.getoption("--benchmarks", default=False):
        return

    terminalreporter.ensure_newline()
    terminalreporter.section("Benchmark results", sep="=", bold=True, cyan=True)
    terminalreporter.line("")

    for report in terminalreporter.getreports(""):
        if report.when != "teardown":
            continue

        props = dict(report.user_properties)

        html_path = props.pop("profile_html", None)
        if not html_path:
            continue

        relative_path = html_path.relative_to(Path.cwd())

        duration = props.pop("profile_duration", 0)

        terminalreporter.ensure_newline()
        terminalreporter.line(f"{report.nodeid}", cyan=True)
        terminalreporter.line(f"  Took {duration:.3f} seconds")
        terminalreporter.line(f"  Details: ./{relative_path}")

        for k, v in props.items():
            terminalreporter.line(f"  {k}: {v}")

        terminalreporter.line("")
