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
import "./secondary-nozzle";
import { store } from "./store";

import exampleStarted from "./example-data/00-started.json";
import exampleMovingToReference from "./example-data/01-moving_to_reference.json";
import exampleMovedToReference from "./example-data/02-moved_to_reference.json";
import exampleMeasuring from "./example-data/03-measuring.json";
import exampleMeasured from "./example-data/04-measured.json";
import exampleDone from "./example-data/05-done.json";
import exampleFailed from "./example-data/failed.json";
import exampleModified from "./example-data/modified.json";

const entries = mapValues(
    {
        started: exampleStarted,
        "moving to reference": { ...exampleMovingToReference, busy: true },
        "moved to reference": exampleMovedToReference,
        measuring: { ...exampleMeasuring, busy: true },
        measured: exampleMeasured,
        errored: exampleFailed,
        modified: exampleModified,
        done: exampleDone,
    },
    (data) => ({
        setup() {
            store.set(store.getInitial());
            store.set(data as Check);
            hostStore.set({ busy: (data as { busy?: boolean }).busy ?? false });
        },
        render() {
            return html`<df-check-secondary-nozzle></df-check-secondary-nozzle>`;
        },
    }),
) satisfies GalleryEntries;

export default entries;
