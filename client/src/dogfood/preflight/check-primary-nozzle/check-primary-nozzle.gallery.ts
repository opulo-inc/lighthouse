/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import type { NozzleXYZ } from "../common/measure-nozzle-workflow";
import "./check-primary-nozzle";
import { store } from "./store";

const exampleNozzle: NozzleXYZ = { name: "left", position: [1, 2, 3], reference_position: [0, 0, 0] };

export default {
    initial: {
        setup() {
            store.set({ ...store.getInitial(), state: "initial", initial: exampleNozzle });
        },
        render() {
            return html`<df-check-primary-nozzle></df-check-primary-nozzle>`;
        },
    },
    pending: {
        setup() {
            store.set({ ...store.getInitial(), state: "pending", initial: exampleNozzle, pending: exampleNozzle });
        },
        render() {
            return html`<df-check-primary-nozzle></df-check-primary-nozzle>`;
        },
    },
} satisfies GalleryEntries;
