# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common import resources

from .placement_info import load_placement_file


def test_load_placement_file():
    placements = load_placement_file(resources.datasets_path("placement-data/ftp-top.pos"))

    assert len(placements) == 83

    # Ref     Val        Package                    PosX       PosY       Rot  Side
    # D1        LED_Small  LED_0603_1608Metric     37.5000    47.5000    0.0000  top
    d1 = placements["D1"]

    assert d1.reference == "D1"
    assert d1.value == "LED_Small"
    assert d1.package == "LED_0603_1608Metric"
    assert d1.position == (37.5, 47.5)
    assert d1.rotation == 0
    assert d1.side == "top"
