/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import { store, type CheckFeederActivity } from "./store";

import "./check-feeder";

import checkingPickXYZData from "./example-data/checking-pick-xyz.json";
import doneData from "./example-data/done.json";
import movingToPickXYZData from "./example-data/moving-to-pick-xyz.json";
import notPresentData from "./example-data/not-present.json";
import presentData from "./example-data/present.json";
import readyData from "./example-data/ready.json";

function makeEntry(example: CheckFeederActivity) {
    return {
        setup() {
            store.set({ ...store.getInitial(), ...example });
        },
        render() {
            return html`<df-check-feeder></df-check-feeder>`;
        },
    };
}

export default {
    "not present": makeEntry(notPresentData.state as CheckFeederActivity),
    present: makeEntry(presentData.state as CheckFeederActivity),
    "moving to pick xyz": makeEntry(movingToPickXYZData.state as CheckFeederActivity),
    "checking pick xyz": makeEntry(checkingPickXYZData.state as CheckFeederActivity),
    ready: makeEntry(readyData.state as CheckFeederActivity),
    done: makeEntry(doneData.state as CheckFeederActivity),
} satisfies GalleryEntries;
