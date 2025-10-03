/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import exampleDataErr from "./example-data-err.json";
import exampleDataOk from "./example-data-ok.json";
import "./review-align";
import { store, type ReviewAlign } from "./store";

export default {
    failed: {
        setup() {
            store.set(exampleDataErr as unknown as ReviewAlign);
        },
        render() {
            return html`<df-review-align></df-review-align>`;
        },
    },
    success: {
        setup() {
            store.set(exampleDataOk as unknown as ReviewAlign);
        },
        render() {
            return html`<df-review-align></df-review-align>`;
        },
    },
} satisfies GalleryEntries;
