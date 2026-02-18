/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { createExamples, examplesToEntries, setupExample } from "@glimmer/dogfood/common/gallery";
import { html } from "@glimmer/lit";

import "./boards";
import type { BoardCheck, Check } from "./schema";
import { boardStore, store } from "./store";

import examplesJson from "glob:./example-data/**/*.json";

const entries = examplesToEntries(createExamples<Check | BoardCheck>(examplesJson), (example) => ({
    setup() {
        if (example.name.endsWith(".board.json")) {
            setupExample(boardStore, example.data as BoardCheck);
        } else {
            setupExample(store, example.data as Check);
        }
    },
    render() {
        return html`<pf-boards></pf-boards>`;
    },
}));

export default entries;
