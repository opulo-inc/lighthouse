/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { createExamples, examplesToEntries } from "@glimmer/dogfood/common/gallery";
import { html } from "@glimmer/lit";

import "./placement-details";
import type { Flight } from "./schema";

import examplesJson from "glob:./example-data/**/takeover_*{err,ok}/*.json";

const entries = examplesToEntries(createExamples<Flight>(examplesJson), ({ data }) => ({
    render() {
        const placement = data.current_placement;
        return html`<df-placement-details .placement=${placement}></df-placement-details>`;
    },
}));

export default entries;
