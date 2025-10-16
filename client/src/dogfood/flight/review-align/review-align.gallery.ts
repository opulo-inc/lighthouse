/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import _exampleDataErr from "./example-data-err.json";
import _exampleDataOk from "./example-data-ok.json";
import "./review-align";
import { store, type ReviewAlign } from "./store";

const exampleDataErr = _exampleDataErr as unknown as ReviewAlign;
const exampleDataOk = _exampleDataOk as unknown as ReviewAlign;

export default {
    success: {
        setup() {
            store.set(store.getInitial());
            store.set(exampleDataOk);
        },
        render() {
            return html`<df-review-align></df-review-align>`;
        },
    },
    "success + adjust alignment": {
        setup() {
            store.set(store.getInitial());
            store.set({ ...exampleDataOk, did_adjust_alignment: true });
        },
        render() {
            return html`<df-review-align></df-review-align>`;
        },
    },
    "success + adjust options": {
        setup() {
            store.set(store.getInitial());
            store.set({ ...exampleDataOk, did_adjust_detection_options: true });
        },
        render() {
            return html`<df-review-align></df-review-align>`;
        },
    },
    failed: {
        setup() {
            store.set(store.getInitial());
            store.set(exampleDataErr);
        },
        render() {
            return html`<df-review-align></df-review-align>`;
        },
    },
    "failed + adjust alignment": {
        setup() {
            store.set(store.getInitial());
            store.set({ ...exampleDataErr, did_adjust_alignment: true });
        },
        render() {
            return html`<df-review-align></df-review-align>`;
        },
    },
    manual: {
        setup() {
            store.set(store.getInitial());
            const data = structuredClone(exampleDataOk);
            data.placement.align_result!.value!.method = "manual";
            store.set({ ...data });
        },
        render() {
            return html`<df-review-align></df-review-align>`;
        },
    },
} satisfies GalleryEntries;
