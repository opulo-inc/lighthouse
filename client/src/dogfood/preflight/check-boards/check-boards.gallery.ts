/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import { emptyBoard, store, type PendingBoards } from "./store";

import "./check-boards";

const examplePendingBoards: PendingBoards = {
    initial: {
        boards: {
            first: {
                ...emptyBoard(),
                name: "Example 1",
            },
            second: {
                ...emptyBoard(),
                name: "Example 2",
            },
            third: {
                ...emptyBoard(),
                name: "Example 3",
            },
        },
    },
    boards: {},
};

export default {
    initial: {
        setup() {
            store.set({
                ...store.getInitial(),
                state: "initial",
                pending: examplePendingBoards,
            });
        },
        render() {
            return html`<df-check-boards></df-check-boards>`;
        },
    },
} satisfies GalleryEntries;
