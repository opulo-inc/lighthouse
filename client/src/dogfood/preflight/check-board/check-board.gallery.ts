/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import { emptyBoardPose } from "@glimmer/dogfood/common/pnp";
import "./check-board";
import { store, type Board } from "./store";

const exampleBoard: Board = {
    name: "Example",
    fiducials: {},
    rough_pose: emptyBoardPose(),
    measured_pose: emptyBoardPose(),
};

export default {
    initial: {
        setup() {
            store.set({ ...store.getInitial(), state: "initial", initial: exampleBoard });
        },
        render() {
            return html`<df-check-board></df-check-board>`;
        },
    },
    pending: {
        setup() {
            store.set({ ...store.getInitial(), state: "pending", initial: exampleBoard, pending: exampleBoard });
        },
        render() {
            return html`<df-check-board></df-check-board>`;
        },
    },
} satisfies GalleryEntries;
