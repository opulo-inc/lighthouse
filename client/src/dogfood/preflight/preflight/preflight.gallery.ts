/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./preflight";
import { store, type Preflight } from "./store";

import { mapValues } from "@glimmer/common/object";
import exampleCheckMechanicalHome from "./example-data/00_at_check_mechanical_home.json";
import exampleCheckVisualHome from "./example-data/01_at_check_visual_home.json";
import exampleCheckPrimaryNozzle from "./example-data/02_at_check_primary_nozzle.json";
import exampleCheckBottomCamera from "./example-data/03_at_check_bottom_camera.json";
import exampleCheckSecondaryNozzle from "./example-data/04_at_check_secondary_nozzle.json";
import exampleCheckFeeders from "./example-data/05_at_check_feeders.json";
import exampleCheckBoards from "./example-data/06_at_check_boards.json";
import exampleReview from "./example-data/07_at_review.json";

const entries = mapValues(
    {
        "1: mechanical home": exampleCheckMechanicalHome,
        "2: visual home": exampleCheckVisualHome,
        "3: primary nozzle": exampleCheckPrimaryNozzle,
        "4: bottom camera": exampleCheckBottomCamera,
        "5: secondary nozzle": exampleCheckSecondaryNozzle,
        "6: feeders": exampleCheckFeeders,
        "7: boards": exampleCheckBoards,
        "8: review": exampleReview,
    },
    (data) => ({
        setup() {
            store.set(store.getInitial());
            store.set(data as unknown as Preflight);
        },
        render() {
            return html`<df-preflight></df-preflight>`;
        },
    }),
);

export default entries satisfies GalleryEntries;
