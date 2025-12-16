/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./check-primary-nozzle";
import type { CheckPrimaryNozzle } from "./schema";
import { store } from "./store";

import exampleDone from "./example-data/done.json";
import exampleInitial from "./example-data/initial.json";
import exampleMovingToReference from "./example-data/moving_to_reference.json";
import examplePending from "./example-data/pending.json";
import examplePrepared from "./example-data/prepared.json";

const entries = mapValues(
    {
        initial: exampleInitial,
        prepared: examplePrepared,
        "moving to reference": { ...exampleMovingToReference, busy: true },
        pending: examplePending,
        done: exampleDone,
    },
    (data) => ({
        setup() {
            store.set(store.getInitial());
            store.set(data as CheckPrimaryNozzle);
        },
        render() {
            return html`<df-check-primary-nozzle></df-check-primary-nozzle>`;
        },
    }),
) satisfies GalleryEntries;

export default entries;
