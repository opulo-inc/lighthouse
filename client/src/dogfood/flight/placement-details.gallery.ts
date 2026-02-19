/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Path } from "@glimmer/common/path";
import { createExamples, examplesToEntries } from "@glimmer/dogfood/common/gallery";
import { html } from "@glimmer/lit";

import "./placement-details";
import type { Flight } from "./schema";

import allExamplesJson from "glob:./example-data/**/*.json";

const allExamples = createExamples<Flight>(allExamplesJson);

const examples = [];

const seenStates = new Set();
for (const example of allExamples) {
    const placement = example.data.boards[0]?.placements[1];
    if (!placement) continue;

    const statePathParts = [
        placement.takeover_state ?? "-",
        placement.state,
        placement.picked_part?.by ?? "-",
        placement.aligned_part?.by ?? "-",
    ];
    const statePath = new Path(...statePathParts);

    if (seenStates.has(statePath.path)) continue;
    seenStates.add(statePath.path);

    examples.push({ ...example, path: statePath });
}
examples.sort((a, b) => a.path.localeCompare(b.path));

const entries = examplesToEntries(examples, ({ data }) => ({
    render() {
        const placement = data.current_placement ?? data.boards[0]?.placements[0] ?? null;
        return html`<df-placement-details .placement=${placement}></df-placement-details>`;
    },
}));

export default entries;
