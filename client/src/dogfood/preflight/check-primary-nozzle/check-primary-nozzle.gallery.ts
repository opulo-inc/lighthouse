/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import { emptyNozzleXYZ, store, type PendingNozzleXYZ } from "./store";

import "./check-primary-nozzle";

const examplePendingNozzle: PendingNozzleXYZ = {
    initial: { ...emptyNozzleXYZ(), name: "left" },
    position: [1, 2, 3],
};

export default {
    initial: {
        setup() {
            store.set({ ...store.getInitial(), state: "initial", pending: examplePendingNozzle });
        },
        render() {
            return html`<df-check-primary-nozzle></df-check-primary-nozzle>`;
        },
    },
    pending: {
        setup() {
            store.set({ ...store.getInitial(), state: "pending", pending: examplePendingNozzle });
        },
        render() {
            return html`<df-check-primary-nozzle></df-check-primary-nozzle>`;
        },
    },
} satisfies GalleryEntries;
