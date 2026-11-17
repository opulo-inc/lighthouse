# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common import resources
from glimmer.common.result import is_err_type, unwrap

from . import pos_importer


def test_import_ring_light():
    res = pos_importer.import_from_file(resources.path("ringlight-top.pos"))
    sess = unwrap(res)
    job = sess.job

    assert len(job.boards) == 1
    board = job.boards["ringlight-top-board"]

    assert len(board.placements) == 19
    assert len(board.fiducials) == 3
    assert len(job.parts) == 4
    assert len(sess.feeders) == 4

    expected_placements = (
        ("C1", "100nF", "C_0805_2012Metric", 15.0985, 35.5456, -90.0000),
        ("C2", "100nF", "C_0805_2012Metric", 5.5417, 27.5265, -45.0000),
        ("C3", "100nF", "C_0805_2012Metric", 4.4544, 15.0985, 0.0000),
        ("C4", "100nF", "C_0805_2012Metric", 12.4735, 5.5417, 45.0000),
        ("C5", "100nF", "C_0805_2012Metric", 24.9015, 4.4544, 90.0000),
        ("C6", "100nF", "C_0805_2012Metric", 34.4583, 12.4735, 135.0000),
        ("C7", "100nF", "C_0805_2012Metric", 35.5456, 24.9015, 180.0000),
        ("C9", "100nF", "C_0805_2012Metric", 23.5000, 31.0000, 180.0000),
        ("C10", "100nF", "C_0805_2012Metric", 28.6718, 34.9718, -135.0000),
        ("D1", "WS2812B", "LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm", 20.0000, 35.0000, 0.0000),
        ("D2", "WS2812B", "LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm", 9.3934, 30.6066, 45.0000),
        ("D3", "WS2812B", "LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm", 5.0000, 20.0000, 90.0000),
        ("D4", "WS2812B", "LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm", 9.3934, 9.3934, 135.0000),
        ("D5", "WS2812B", "LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm", 20.0000, 5.0000, 180.0000),
        ("D6", "WS2812B", "LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm", 30.6066, 9.3934, -135.0000),
        ("D7", "WS2812B", "LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm", 35.0000, 20.0000, -90.0000),
        ("D8", "WS2812B", "LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm", 30.6066, 30.6066, -45.0000),
        ("R1", "330R", "R_0805_2012Metric", 25.3000, 36.3000, 180.0000),
        ("U1", "74AHCT1G32", "SOT-353_SC-70-5", 25.1000, 33.7000, 180.0000),
    )
    for ref, val, package, x, y, r in expected_placements:
        placement = board.placements[ref]
        assert placement.name == ref
        assert placement.value == val
        assert placement.package == package
        assert placement.position.x == x
        assert placement.position.y == y
        assert placement.rotation.degrees == r

    expected_fiducials = (
        ("FID1", 15.7500, 31.0000),
        ("FID2", 9.2500, 15.2500),
        ("FID3", 31.0000, 15.4000),
    )
    for ref, x, y in expected_fiducials:
        fiducial = board.fiducials[ref]
        assert fiducial.name == ref
        assert fiducial.position.x == x
        assert fiducial.position.y == y

    expected_parts = (
        "C_0805_2012Metric_100nF",
        "LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm_WS2812B",
        "R_0805_2012Metric_330R",
        "SOT-353_SC-70-5_74AHCT1G32",
    )
    for part in expected_parts:
        assert part in job.parts


def test_import_error_malformed_line():
    res = pos_importer.import_from_str(
        "test.pos",
        """
# Ref     Val         Package                                  PosX       PosY       Rot  Side
C1        100nF       C_0805_2012Metric                     15.0985    35.5456  -90.0000  top
# Next line is missing required fields
C2        100nF       C_0805_2012Metric                     15.0985
    """,
    )

    assert is_err_type(res, pos_importer.ImportError)


def test_import_error_invalid_values():
    res = pos_importer.import_from_str(
        "test.pos",
        """
# Ref     Val         Package                                  PosX       PosY       Rot  Side
C1        100nF       C_0805_2012Metric                     15.0985    35.5456  -90.0000  top
# Next line has unparsable numbers
C2        100nF       C_0805_2012Metric                     15.0985   abc  -90.0000  top
    """,
    )

    assert is_err_type(res, pos_importer.ImportError)
    assert "float" in res.error.message


def test_import_error_empty():
    res = pos_importer.import_from_str(
        "test.pos",
        """
    """,
    )

    assert is_err_type(res, pos_importer.ImportError)
    assert "no placements" in res.error.message
