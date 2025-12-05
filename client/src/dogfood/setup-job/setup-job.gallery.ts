/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import _exampleData from "./example-data/example.json";
import "./setup-job";
import { store, type SetupJob } from "./store";

const exampleData = _exampleData as unknown as SetupJob;

export default {
    default: {
        setup() {
            store.set(store.getInitial());
            store.set(exampleData);
        },
        render() {
            return html`<df-setup-job></df-setup-job>`;
        },
    },
} satisfies GalleryEntries;
