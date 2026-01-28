/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import { hostStore } from "@glimmer/dogfood/stores";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./bottom-camera";
import type { Check } from "./schema";
import { store } from "./store";

import exampleStarted from "./example-data/00-started.json";
import exampleMovingToInitial from "./example-data/01-moving_to_initial.json";
import exampleMovedToInitial from "./example-data/02-moved_to_initial.json";
import exampleMeasuringPosition from "./example-data/03-measuring_position.json";
import examplePositionMeasured from "./example-data/04-position_measured.json";
import examplePositionConfirmed from "./example-data/05-position_confirmed.json";
import exampleMeasuringPixelsPerMM from "./example-data/06-measuring_pixels_per_mm.json";
import examplePixelsPerMMMeasured from "./example-data/07-pixels_per_mm_measured.json";
import exampleDone from "./example-data/08-done.json";
import examplePixelsPerMMFailed from "./example-data/pixels_per_mm_failed.json";
import examplePositionFailed from "./example-data/position_failed.json";
import examplePositionModified from "./example-data/position_modified.json";

const entries = mapValues(
    {
        started: exampleStarted,
        "moving to initial": { ...exampleMovingToInitial, busy: true },
        "moved to initial": exampleMovedToInitial,
        "measuring position": { ...exampleMeasuringPosition, busy: true },
        "position measured": examplePositionMeasured,
        "position failed": examplePositionFailed,
        "position modified": examplePositionModified,
        "position confirmed": examplePositionConfirmed,
        "measuring pixels/mm": { ...exampleMeasuringPixelsPerMM, busy: true },
        "pixels/mm measured": examplePixelsPerMMMeasured,
        "pixels/mm failed": examplePixelsPerMMFailed,
        done: exampleDone,
    },
    (data) => ({
        setup() {
            store.set(store.getInitial());
            store.set(data as Check);
            hostStore.set({ busy: (data as { busy?: boolean }).busy ?? false });
        },
        render() {
            return html`<pf-bottom-camera></pf-bottom-camera>`;
        },
    }),
) satisfies GalleryEntries;

export default entries;
