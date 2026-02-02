/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import _exampleData from "./example-data.json";

import "./review-pick";
import { store, type ReviewPick } from "./store";

const exampleData = _exampleData as unknown as ReviewPick;

export default {
    success: {
        setup() {
            store.set(store.getInitial());
            store.set(exampleData);
        },
        render() {
            return html`<df-review-pick></df-review-pick>`;
        },
    },
    "success + adjust": {
        setup() {
            store.set(store.getInitial());
            store.set({ ...exampleData, did_adjust_position: true });
        },
        render() {
            return html`<df-review-pick></df-review-pick>`;
        },
    },
} satisfies GalleryEntries;
