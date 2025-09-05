/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import { emptyBoardPose } from "@glimmer/dogfood/common/pnp";
import type { Board } from "../check-board/store";
import type { Feeder } from "../check-feeder/store";
import type { FiducialMeasureOptions } from "../common/measure-fiducial-workflow";
import "./review-preflight";
import { store } from "./store";

const exampleFeeder: Feeder = {
    name: "feeder:1",
    nozzle: "left",
    present: true,
    position: [1, 2, 3],
    part: "example-part",
};

const exampleFeeders = {
    "feeder:1": exampleFeeder,
    "feeder:2": { ...exampleFeeder, name: "feeder:2" },
    "feeder:3": { ...exampleFeeder, name: "feeder:3" },
    "feeder:4": { ...exampleFeeder, name: "feeder:4" },
};

const emptyFiducialOptions: FiducialMeasureOptions = { diameter: 1, light_sensitivity: 0.5 };

const exampleBoard: Board = {
    name: "Example",
    fiducials: {
        fid1: { name: "fid1", position: [1, 2], options: emptyFiducialOptions },
        fid2: { name: "fid2", position: [2, 3], options: emptyFiducialOptions },
        fid3: { name: "fid3", position: [3, 4], options: emptyFiducialOptions },
        fid4: { name: "fid4", position: [4, 5], options: emptyFiducialOptions },
    },
    rough_pose: emptyBoardPose(),
    measured_pose: emptyBoardPose(),
};

const exampleBoards = { example: exampleBoard };

export default {
    initial: {
        setup() {
            store.set({ ...store.getInitial(), boards: exampleBoards, feeders: exampleFeeders });
        },
        render() {
            return html`<df-review-preflight></df-review-preflight>`;
        },
    },
} satisfies GalleryEntries;
