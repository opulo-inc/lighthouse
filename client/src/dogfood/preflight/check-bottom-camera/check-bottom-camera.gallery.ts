/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./check-bottom-camera";
import type { CheckBottomCamera } from "./schema";
import { store } from "./store";

import exampleDone from "./example-data/done.json";
import exampleInitial from "./example-data/initial.json";
import exampleMeasuringPixelsPerMM from "./example-data/measuring_pixels_per_mm.json";
import exampleMeasuringPosition from "./example-data/measuring_position.json";
import exampleMovedToStart from "./example-data/moved_to_start.json";
import exampleMovingToStart from "./example-data/moving_to_start.json";
import examplePixelsPerMMErrored from "./example-data/pixels_per_mm_failed.json";
import examplePixelsPerMMMeasured from "./example-data/pixels_per_mm_measured.json";
import examplePositionConfirmed from "./example-data/position_confirmed.json";
import examplePositionErrored from "./example-data/position_failed.json";
import examplePositionMeasured from "./example-data/position_measured.json";
import examplePositionModified from "./example-data/position_modified.json";
import examplePrepared from "./example-data/prepared.json";

const entries = mapValues(
    {
        initial: exampleInitial,
        prepared: examplePrepared,
        "moving to start": { ...exampleMovingToStart, busy: true },
        "moved to start": exampleMovedToStart,
        "measuring position": exampleMeasuringPosition,
        "position measured": examplePositionMeasured,
        "position errored": examplePositionErrored,
        "position modified": examplePositionModified,
        "position confirmed": examplePositionConfirmed,
        "measuring pixels/mm": exampleMeasuringPixelsPerMM,
        "pixels/mm measured": examplePixelsPerMMMeasured,
        "pixels/mm errored": examplePixelsPerMMErrored,
        done: exampleDone,
    },
    (data) => ({
        setup() {
            store.set(store.getInitial());
            store.set(data as CheckBottomCamera);
        },
        render() {
            return html`<df-check-bottom-camera></df-check-bottom-camera>`;
        },
    }),
) satisfies GalleryEntries;

export default entries;
