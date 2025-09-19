/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import { emptyBoardPose } from "@glimmer/dogfood/common/pnp";

import type { ConfirmedBoard } from "../common/boards";
import { type ConfirmedFeeder } from "../common/feeders";
import { emptyConfirmedFiducial, emptyFiducial, type ConfirmedFiducial } from "../common/fiducials";

import { store } from "./store";

import "./review-preflight";

const exampleConfirmedFeeder = (name: string): ConfirmedFeeder => ({
    initial: {
        name,
        nozzle: "left",
        part: "example-part",
        position: null,
    },
    position: [1, 2, 3],
});

const exampleFeeders = {
    "feeder:1": exampleConfirmedFeeder("feeder:1"),
    "feeder:2": exampleConfirmedFeeder("feeder:2"),
    "feeder:3": exampleConfirmedFeeder("feeder:3"),
    "feeder:4": exampleConfirmedFeeder("feeder:4"),
};

const exampleConfirmedFiducial = (board_name: string, name: string): ConfirmedFiducial =>
    emptyConfirmedFiducial({ ...emptyFiducial(), board_name, name });

const exampleConfirmedBoard = (name: string): ConfirmedBoard => ({
    posed: {
        initial: {
            name,
            rough_pose: emptyBoardPose(),
            fiducials: {},
            pose: null,
        },
        fiducials: {
            fid1: exampleConfirmedFiducial(name, "fid1"),
            fid2: exampleConfirmedFiducial(name, "fid2"),
            fid3: exampleConfirmedFiducial(name, "fid3"),
        },
        pose: emptyBoardPose(),
    },
});

const exampleConfirmedBoards = {
    board1: exampleConfirmedBoard("board1"),
    board2: exampleConfirmedBoard("board2"),
};

export default {
    initial: {
        setup() {
            store.set({ ...store.getInitial(), boards: exampleConfirmedBoards, feeders: exampleFeeders });
        },
        render() {
            return html`<df-review-preflight></df-review-preflight>`;
        },
    },
} satisfies GalleryEntries;
