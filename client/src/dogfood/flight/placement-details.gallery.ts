/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Path } from "@glimmer/common/path";
import { createExamples, examplesToEntries, type Example } from "@glimmer/dogfood/common/gallery";
import { html } from "@glimmer/lit";

import "./placement-details";
import type { Flight, Placement } from "./schema";

import allExamplesJson from "glob:./example-data/**/*.json";
import { store } from "./store";

const allExamples = createExamples<Flight>(allExamplesJson);

const examples: Example<Placement>[] = [];

const seenStates = new Set();
for (const example of allExamples) {
    const placement = example.data.current_placement;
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

    examples.push({ ...example, path: statePath, data: placement });
}
examples.sort((a, b) => a.path.localeCompare(b.path));

const entries = examplesToEntries(examples, ({ data }) => ({
    setup({ stub }) {
        store.set({});
        stub("flight.get_placement", () => {
            return { result: data };
        });
    },
    render() {
        return html`<df-placement-details
            board-name=${data.board_name}
            placement-name=${data.name}></df-placement-details>`;
    },
}));

export default entries;
