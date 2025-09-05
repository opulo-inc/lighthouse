/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import { emptyBoardPose } from "../../common/pnp";
import type { Board } from "../check-board/store";
import "./check-boards";
import { store } from "./store";

const exampleBoard: Board = {
    name: "Example",
    fiducials: {},
    rough_pose: emptyBoardPose(),
    measured_pose: emptyBoardPose(),
};

const exampleBoards = {
    first: exampleBoard,
    second: exampleBoard,
    third: exampleBoard,
};

export default {
    initial: {
        setup() {
            store.set({
                ...store.getInitial(),
                state: "initial",
                boards: exampleBoards,
            });
        },
        render() {
            return html`<df-check-boards></df-check-boards>`;
        },
    },
} satisfies GalleryEntries;
