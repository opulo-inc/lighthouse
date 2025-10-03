/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import exampleData from "./example-data.json";
import "./flight";
import { store, type Flight } from "./store";

export default {
    initial: {
        setup() {
            store.set(exampleData as unknown as Flight);
        },
        render() {
            return html`<df-flight></df-flight>`;
        },
    },
} satisfies GalleryEntries;
