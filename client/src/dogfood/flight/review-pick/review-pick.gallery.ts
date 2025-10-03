/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import exampleData from "./example-data.json";

import "./review-pick";
import { store, type ReviewPick } from "./store";

export default {
    default: {
        setup() {
            store.set(exampleData as unknown as ReviewPick);
        },
        render() {
            return html`<df-review-pick></df-review-pick>`;
        },
    },
} satisfies GalleryEntries;
