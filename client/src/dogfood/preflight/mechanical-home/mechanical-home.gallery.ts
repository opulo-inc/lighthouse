/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import { hostStore } from "@glimmer/dogfood/stores";
import "./mechanical-home";
import type { Check } from "./schema";
import { store } from "./store";

import examplePreparing from "./example-data/00-preparing.json";
import examplePrepared from "./example-data/01-prepared.json";
import exampleHoming from "./example-data/02-homing.json";
import exampleHomed from "./example-data/03-homed.json";
import exampleDone from "./example-data/04-done.json";
import exampleFailed from "./example-data/failed.json";
import exampleOptional from "./example-data/optional.json";

const entries = mapValues(
    {
        optional: exampleOptional,
        preparing: { ...examplePreparing, busy: true },
        prepared: examplePrepared,
        homing: { ...exampleHoming, busy: true },
        homed: exampleHomed,
        failed: exampleFailed,
        done: exampleDone,
    },
    (data) => ({
        setup() {
            store.set(store.getInitial());
            store.set(data as Check);
            const busy = (data as { busy?: boolean }).busy ?? false;
            hostStore.set({ busy });
        },
        render() {
            return html`<pf-mechanical-home></pf-mechanical-home>`;
        },
    }),
);

export default entries satisfies GalleryEntries;
