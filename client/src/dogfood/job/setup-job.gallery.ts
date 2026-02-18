/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { createExamples, examplesToEntries, setupExample } from "@glimmer/dogfood/common/gallery";
import { html } from "@glimmer/lit";

import "./setup-job";
import { store } from "./store";

import examplesJson from "glob:./example-data/**/*.json";
import type { Job } from "./schema";

const entries = examplesToEntries(createExamples<Job>(examplesJson), ({ data }) => ({
    setup() {
        setupExample(store, data);
    },
    render() {
        return html`<df-setup-job></df-setup-job>`;
    },
}));

export default entries;
