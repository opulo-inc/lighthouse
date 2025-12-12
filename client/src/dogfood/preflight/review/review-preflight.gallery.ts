/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./review-preflight";
import type { Review } from "./schema";
import { store } from "./store";

import exampleDone from "./example-data/done.json";
import exampleInitial from "./example-data/initial.json";
import exampleReady from "./example-data/ready.json";
import exampleViewingBottomCameraHead from "./example-data/viewing_item_bottom_camera_head.json";
import exampleViewingBottomCameraNozzle from "./example-data/viewing_item_bottom_camera_nozzle_right.json";
import exampleViewingFeederHead from "./example-data/viewing_item_feeder_photon:1_head.json";
import exampleViewingFeederNozzle from "./example-data/viewing_item_feeder_photon:1_nozzle_left.json";
import exmapleViewingFiducialHead from "./example-data/viewing_item_fiducial_ring-light_FID1_head.json";
import exampleViewingFiducialNozzle from "./example-data/viewing_item_fiducial_ring-light_FID1_nozzle_right.json";
import exampleViewingPlacementHead from "./example-data/viewing_item_placement_ring-light_D1_head.json";
import exampleViewingPlacementNozzle from "./example-data/viewing_item_placement_ring-light_D1_nozzle_right.json";
import exampleViewingVisualHomeHead from "./example-data/viewing_item_visual_home_head.json";
import exampleViewingVisualHomeNozzle from "./example-data/viewing_item_visual_home_nozzle_left.json";

const entries = mapValues(
    {
        initial: exampleInitial,
        ready: exampleReady,
        exampleViewingVisualHomeHead,
        exampleViewingVisualHomeNozzle,
        exampleViewingBottomCameraHead,
        exampleViewingBottomCameraNozzle,
        exampleViewingFeederHead,
        exampleViewingFeederNozzle,
        exmapleViewingFiducialHead,
        exampleViewingFiducialNozzle,
        exampleViewingPlacementHead,
        exampleViewingPlacementNozzle,
        done: exampleDone,
    },
    (data) => ({
        setup() {
            store.set(store.getInitial());
            store.set(data as unknown as Review);
        },
        render() {
            return html`<df-review-preflight></df-review-preflight>`;
        },
    }),
) satisfies GalleryEntries;

export default entries;
