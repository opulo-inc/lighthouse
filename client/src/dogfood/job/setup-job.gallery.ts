/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./setup-job";
import { store } from "./store";

import exampleData from "./example-data/example.json";
import type { Job } from "./schema";

export default {
    default: {
        setup() {
            store.set(store.getInitial());
            store.set(exampleData as unknown as Job);
        },
        render() {
            return html`<df-setup-job></df-setup-job>`;
        },
    },
} satisfies GalleryEntries;
