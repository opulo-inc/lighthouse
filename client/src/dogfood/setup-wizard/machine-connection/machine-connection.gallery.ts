/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { createExamples, examplesToEntries, setupExample } from "@glimmer/dogfood/common/gallery";
import { html } from "@glimmer/lit";

import "./machine-connection";
import type { Check } from "./schema";
import { store } from "./store";

import examplesJson from "glob:./example-data/**/*.json";

const entries = examplesToEntries(createExamples<Check>(examplesJson), ({ data }) => ({
    setup() {
        setupExample(store, data, {
            busy: ["connecting"].includes(data.state),
        });
    },
    render() {
        return html`<pf-machine-connection></pf-machine-connection>`;
    },
}));

export default entries;
