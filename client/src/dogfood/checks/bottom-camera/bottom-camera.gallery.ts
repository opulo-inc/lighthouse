/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { createExamples, examplesToEntries, setupExample } from "@glimmer/dogfood/common/gallery";

import { html } from "@glimmer/lit";

import "./bottom-camera";
import type { Check } from "./schema";
import createStore from "./store";

import examplesJson from "glob:./example-data/**/*.json";

const store = createStore("preflight/bottom_camera");

const entries = examplesToEntries(createExamples<Check>(examplesJson), ({ data }) => ({
    setup() {
        setupExample(store.store, data, {
            busy: ["measuring_position", "measuring_pixels_per_mm", "moving_to_initial"].includes(data.state),
        });
    },
    render() {
        return html`<pf-bottom-camera .store=${store}></pf-bottom-camera>`;
    },
}));

export default entries;
