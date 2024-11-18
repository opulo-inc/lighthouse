# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


try:
    import linuxpy.video.device as v4l2
    from linuxpy.video.raw import v4l2_query_ext_ctrl

except (ImportError, OSError):
    from ._linuxpy_stub import v4l2, v4l2_query_ext_ctrl


__all__ = [
    "v4l2",
    "v4l2_query_ext_ctrl",
]
