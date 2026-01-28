/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import { hostStore } from "@glimmer/dogfood/stores";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import type { Check } from "./schema";
import { store } from "./store";
import "./visual-home";

import exampleStarted from "./example-data/00-started.json";
import exampleMovingToInitial from "./example-data/01-moving_to_initial.json";
import exampleMovedToInitial from "./example-data/02-moved_to_initial.json";
import exampleMeasuring from "./example-data/03-measuring.json";
import exampleMeasured from "./example-data/04-measured.json";
import exampleDone from "./example-data/05-done.json";
import exampleAdjusted from "./example-data/adjusted.json";
import exampleFailed from "./example-data/failed.json";
import exampleOptional from "./example-data/optional.json";

const entries = mapValues(
    {
        optional: exampleOptional,
        started: exampleStarted,
        "moving to initial": { ...exampleMovingToInitial, busy: true },
        "moved to initial": exampleMovedToInitial,
        measuring: { ...exampleMeasuring, busy: true },
        measured: exampleMeasured,
        adjusted: exampleAdjusted,
        failed: exampleFailed,
        done: exampleDone,
    },
    (data) => ({
        setup() {
            store.set(store.getInitial());
            store.set(data as unknown as Check);
            hostStore.set({ busy: (data as { busy?: boolean }).busy ?? false });
        },
        render() {
            return html`<pf-visual-home></pf-visual-home>`;
        },
    }),
) satisfies GalleryEntries;

export default entries;
