/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import exampleDataFailed from "./example-data-failed.json";
import exampleDataSuccess from "./example-data-success.json";
import "./review-feed";
import { store, type ReviewFeed } from "./store";

export default {
    failed: {
        setup() {
            store.set(exampleDataFailed as unknown as ReviewFeed);
        },
        render() {
            return html`<df-review-feed></df-review-feed>`;
        },
    },
    success: {
        setup() {
            store.set(exampleDataSuccess as unknown as ReviewFeed);
        },
        render() {
            return html`<df-review-feed></df-review-feed>`;
        },
    },
} satisfies GalleryEntries;
