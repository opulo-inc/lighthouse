# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import replace
from typing import cast

from glimmer.common.result import Err, Ok
from glimmer.dogfood.app.managed_images import SupportsSaveImage

from .types import ScalarResult, XYResult, XYZResult


def save_result_image[T: ScalarResult | XYResult | XYZResult](
    session: SupportsSaveImage,
    result: T,
) -> T:
    match result:
        case Ok(measurement):
            image = measurement.image
            if not image:
                return result
            image_ref = session.save_image(image)
            return cast(
                T,
                Ok(
                    replace(
                        measurement,
                        image=image_ref,
                    )
                ),
            )
        case Err(error):
            image = error.image
            if not image:
                return result

            image_ref = session.save_image(image)

            return cast(
                T,
                Err(
                    replace(
                        error,
                        image=image_ref,
                    )
                ),
            )
