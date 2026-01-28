/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import { hostStore } from "@glimmer/dogfood/stores";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./fiducial";
import type { FiducialCheck } from "./schema";
import { fiducialStore } from "./store";

import exampleStarted from "./fiducial-example-data/00-started.json";
import exampleMovingToInitial from "./fiducial-example-data/01-moving_to_initial.json";
import exampleMovedToInitial from "./fiducial-example-data/02-moved_to_initial.json";
import exampleMeasuring from "./fiducial-example-data/03-measuring.json";
import exampleMeasured from "./fiducial-example-data/04-measured.json";
import exampleDone from "./fiducial-example-data/05-done.json";
import exampleFailed from "./fiducial-example-data/failed.json";
import exampleOptional from "./fiducial-example-data/optional.json";

const entries = mapValues(
    {
        optional: exampleOptional,
        started: exampleStarted,
        "moving to initial": { ...exampleMovingToInitial, busy: true },
        "moved to initial": exampleMovedToInitial,
        measuring: { ...exampleMeasuring, busy: true },
        measured: exampleMeasured,
        failed: exampleFailed,
        done: exampleDone,
    },
    (data) => ({
        setup() {
            fiducialStore.set(fiducialStore.getInitial());
            fiducialStore.set(data as unknown as FiducialCheck);
            hostStore.set({ busy: (data as { busy?: boolean }).busy ?? false });
        },
        render() {
            return html`<pf-fiducial></pf-fiducial>`;
        },
    }),
) satisfies GalleryEntries;

export default entries;
