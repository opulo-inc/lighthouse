# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import random
from pathlib import Path

from glimmer.vision import ImageAnnotations, VisionImage
from glimmer.vision.fiducial_detection import (
    annotate_fiducials,
    detect_fiducials,
)

SRC_PATH = Path("/Users/stargirl/Desktop/top-images")
ORIGINALS_PATH = SRC_PATH / "originals"
RESULTS_PATH = SRC_PATH / "new-results"
MM_PER_PIXEL = 0.01302083
PIXELS_PER_MM = 1 / MM_PER_PIXEL
DIAMETER = 1
MARGIN = 0.2


# Remove old results
for path in RESULTS_PATH.glob("*.png"):
    path.unlink()

# Gather sources
sources = list(ORIGINALS_PATH.glob("*.webp"))
sources = random.sample(sources, 500)

# Run!
for n, source in enumerate(sources, 1):
    print(f"Processing {n} of {len(sources)} {source}")

    img: VisionImage = VisionImage.load(source)

    fids = detect_fiducials(
        img,
        diameter_mm=DIAMETER,
        ppmm=PIXELS_PER_MM,
        margin=MARGIN,
    )

    print(f"Found {len(fids)} fiducials")

    draw = ImageAnnotations(img)
    draw.draw_grid(spacing=PIXELS_PER_MM)
    draw.draw_crosshairs()
    annotated = annotate_fiducials(draw, fids)
    annotated.save(str(RESULTS_PATH / source.with_suffix(".png").name))
