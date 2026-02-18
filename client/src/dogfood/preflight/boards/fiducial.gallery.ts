/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { createExamples, examplesToEntries, setupExample } from "@glimmer/dogfood/common/gallery";
import { html } from "@glimmer/lit";

import "./fiducial";
import type { FiducialCheck } from "./schema";
import { fiducialStore } from "./store";

import examplesJson from "glob:./fiducial-example-data/**/*.json";

const entries = examplesToEntries(createExamples<FiducialCheck>(examplesJson), ({ data }) => ({
    setup() {
        setupExample(fiducialStore, data, {
            busy: ["measuring", "moving_to_initial"].includes(data.state),
        });
    },
    render() {
        return html`<pf-fiducial></pf-fiducial>`;
    },
}));

export default entries;
