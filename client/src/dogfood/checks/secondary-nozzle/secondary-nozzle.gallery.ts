/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { createExamples, examplesToEntries, setupExample } from "@glimmer/dogfood/common/gallery";
import { html } from "@glimmer/lit";

import type { Check } from "./schema";
import "./secondary-nozzle";
import createStore from "./store";

import examplesJson from "glob:./example-data/**/*.json";

const store = createStore("preflight/secondary_nozzle");

const entries = examplesToEntries(createExamples<Check>(examplesJson), ({ data }) => ({
    setup() {
        setupExample(store.store, data, {
            busy: ["measuring", "moving_to_reference"].includes(data.state),
        });
    },
    render() {
        return html`<pf-secondary-nozzle .store=${store}></pf-secondary-nozzle>`;
    },
}));

export default entries;
