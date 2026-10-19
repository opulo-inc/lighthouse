/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { createExamples, examplesToEntries, setupExample } from "@glimmer/dogfood/common/gallery";
import { html } from "@glimmer/lit";

import "./mechanical-home";
import type { Check } from "./schema";
import createStore from "./store";

import examplesJson from "glob:./example-data/**/*.json";

const store = createStore("preflight/mechanical_home");

const entries = examplesToEntries(createExamples<Check>(examplesJson), ({ data }) => ({
    setup() {
        setupExample(store.store, data, {
            busy: ["preparing", "homing"].includes(data.state),
        });
    },
    render() {
        return html`<pf-mechanical-home .store=${store}></pf-mechanical-home>`;
    },
}));

export default entries;
