# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common.measure_time import MeasureTime


def test_measure_time():
    with MeasureTime() as timer:
        pass

    assert timer.elapsed is not None
    assert timer.elapsed > 0
