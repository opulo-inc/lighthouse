/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./check-secondary-nozzle";
import type { CheckSecondaryNozzle } from "./schema";
import { store } from "./store";

import exampleDone from "./example-data/done.json";
import exampleFailed from "./example-data/failed.json";
import exampleInitial from "./example-data/initial.json";
import exampleMeasured from "./example-data/measured.json";
import exampleMeasuring from "./example-data/measuring.json";
import exampleMovedToReference from "./example-data/moved_to_reference.json";
import exampleMovingToReference from "./example-data/moving_to_reference.json";
import examplePrepared from "./example-data/prepared.json";

const entries = mapValues(
    {
        initial: exampleInitial,
        prepared: examplePrepared,
        "moving to reference": { ...exampleMovingToReference, busy: true },
        "moved to reference": exampleMovedToReference,
        measuring: { ...exampleMeasuring, busy: true },
        measured: exampleMeasured,
        errored: exampleFailed,
        done: exampleDone,
    },
    (data) => ({
        setup() {
            store.set(store.getInitial());
            store.set(data as CheckSecondaryNozzle);
        },
        render() {
            return html`<df-check-secondary-nozzle></df-check-secondary-nozzle>`;
        },
    }),
) satisfies GalleryEntries;

export default entries;
