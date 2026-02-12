/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./review";
import type { Check } from "./schema";
import { store } from "./store";

import exampleReady from "./example-data/ready.json";

import exampleViewingCameraHead from "./example-data/viewing_item-bottom_camera-head.json";
import exampleViewingCameraLeft from "./example-data/viewing_item-bottom_camera-left.json";
import exampleViewingCameraRight from "./example-data/viewing_item-bottom_camera-right.json";
import exampleViewingFeederHead from "./example-data/viewing_item-feeder-photon:1-head.json";
import exampleViewingFeederLeft from "./example-data/viewing_item-feeder-photon:1-left.json";
import exampleViewingFeederRight from "./example-data/viewing_item-feeder-photon:1-right.json";
import exampleViewingFiducialHead from "./example-data/viewing_item-fiducial-ring-light-FID1-head.json";
import exampleViewingFiducialLeft from "./example-data/viewing_item-fiducial-ring-light-FID1-left.json";
import exampleViewingFiducialRight from "./example-data/viewing_item-fiducial-ring-light-FID1-right.json";
import exampleViewingPlacementHead from "./example-data/viewing_item-placement-ring-light-D1-head.json";
import exampleViewingPlacementLeft from "./example-data/viewing_item-placement-ring-light-D1-left.json";
import exampleViewingPlacementRight from "./example-data/viewing_item-placement-ring-light-D1-right.json";
import exampleViewingHomeHead from "./example-data/viewing_item-visual_home-head.json";
import exampleViewingHomeLeft from "./example-data/viewing_item-visual_home-left.json";
import exampleViewingHomeRight from "./example-data/viewing_item-visual_home-right.json";

const entries = mapValues(
    {
        ready: exampleReady,
        "home head": exampleViewingHomeHead,
        "home left": exampleViewingHomeLeft,
        "home right": exampleViewingHomeRight,
        "camera head": exampleViewingCameraHead,
        "camera left": exampleViewingCameraLeft,
        "camera right": exampleViewingCameraRight,
        "feeder head": exampleViewingFeederHead,
        "feeder left": exampleViewingFeederLeft,
        "feeder right": exampleViewingFeederRight,
        "fiducial head": exampleViewingFiducialHead,
        "fiducial left": exampleViewingFiducialLeft,
        "fiducial right": exampleViewingFiducialRight,
        "placement head": exampleViewingPlacementHead,
        "placement left": exampleViewingPlacementLeft,
        "placement right": exampleViewingPlacementRight,
    },
    (data) => ({
        setup() {
            store.set(store.getInitial());
            const check = data as unknown as Check;
            check.job.boards = [...check.job.boards, ...check.job.boards, ...check.job.boards];
            store.set(check);
        },
        render() {
            return html`<pf-review></pf-review>`;
        },
    }),
) satisfies GalleryEntries;

export default entries;
