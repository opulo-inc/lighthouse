/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import exampleData from "./example-data.json";
import { store, type ReviewPreflight } from "./store";

import "./review-preflight";

export default {
    initial: {
        setup() {
            store.set({ ...store.getInitial(), ...(exampleData as unknown as ReviewPreflight) });
        },
        render() {
            return html`<df-review-preflight></df-review-preflight>`;
        },
    },
} satisfies GalleryEntries;
