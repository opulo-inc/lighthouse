/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import exampleDataErr from "./example-data-err.json";
import exampleDataOk from "./example-data-ok.json";
import "./review-feed";
import { store, type ReviewFeed } from "./store";

export default {
    failed: {
        setup() {
            store.set(exampleDataErr as unknown as ReviewFeed);
        },
        render() {
            return html`<df-review-feed></df-review-feed>`;
        },
    },
    success: {
        setup() {
            store.set(exampleDataOk as unknown as ReviewFeed);
        },
        render() {
            return html`<df-review-feed></df-review-feed>`;
        },
    },
} satisfies GalleryEntries;
