/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import { emptyBoard, emptyPosedBoard, store, type Board, type PosedBoard } from "./store";

import "./check-board";

const exampleBoard: Board = {
    ...emptyBoard(),
    name: "Example",
};

const examplePosedBoard: PosedBoard = {
    ...emptyPosedBoard(exampleBoard),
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
    posed: {
        setup() {
            store.set({ ...store.getInitial(), state: "posed", initial: exampleBoard, posed: examplePosedBoard });
        },
        render() {
            return html`<df-check-board></df-check-board>`;
        },
    },
} satisfies GalleryEntries;
