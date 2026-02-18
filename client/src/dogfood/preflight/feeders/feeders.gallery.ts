/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { createExamples, examplesToEntries, setupExample } from "@glimmer/dogfood/common/gallery";
import { html } from "@glimmer/lit";

import "./feeders";
import type { Check, FeederCheck } from "./schema";
import { feederStore, store } from "./store";

import examplesJson from "glob:./example-data/**/*.json";

const entries = examplesToEntries(createExamples<Check | FeederCheck>(examplesJson), (example) => ({
    setup() {
        if (example.name.endsWith(".feeder.json")) {
            setupExample(feederStore, example.data as FeederCheck, {
                busy: ["checking_presence", "moving_to_pick_position"].includes(example.data.state),
            });
        } else {
            setupExample(store, example.data as Check, {
                busy: ["checking_presence"].includes(example.data.state),
            });
        }
    },
    render() {
        return html`<pf-feeders></pf-feeders>`;
    },
}));
export default entries;
