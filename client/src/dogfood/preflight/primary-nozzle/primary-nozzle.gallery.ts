/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./primary-nozzle";
import type { Check } from "./schema";
import { store } from "./store";

import { hostStore } from "@glimmer/dogfood/stores";
import exampleStarted from "./example-data/00-started.json";
import exampleMovingToReference from "./example-data/01-moving_to_reference.json";
import examplePending from "./example-data/03-pending.json";
import exampleDone from "./example-data/04-done.json";

const entries = mapValues(
    {
        started: exampleStarted,
        "moving to reference": { ...exampleMovingToReference, busy: true },
        pending: examplePending,
        done: exampleDone,
    },
    (data) => ({
        setup() {
            store.set(store.getInitial());
            store.set(data as Check);
            hostStore.set({ busy: (data as { busy?: boolean }).busy ?? false });
        },
        render() {
            return html`<pf-primary-nozzle></pf-primary-nozzle>`;
        },
    }),
) satisfies GalleryEntries;

export default entries;
