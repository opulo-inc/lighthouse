/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { createExamples, examplesToEntries, setupExample } from "@glimmer/dogfood/common/gallery";
import type { GalleryContext, GalleryEntry } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./flight";

import allExamplesJson from "glob:./example-data/**/*.json";

import type { GlSlider } from "@glimmer/elements";
import type { Flight } from "./schema";
import { store } from "./store";

const allExamples = createExamples<Flight>(allExamplesJson);
const groupedExamples = Object.groupBy(allExamples, (example) => example.group);
const timelineGroupNames = ["autonomous_all_fail", "autonomous_all_ok", "takeover_align_and_retry_feed"];
const nonTimelineExamples = allExamples.filter((example) => !timelineGroupNames.includes(example.group));

const timelineEntries = Object.fromEntries(
    timelineGroupNames.map((groupName) => {
        const timeline = groupedExamples[groupName] ?? [];
        let timelineIndex = 0;

        return [
            groupName,
            {
                setup({ stub }) {
                    timelineIndex = 0;
                    stub("flight.get_placement", (req) => {
                        const example = timeline[timelineIndex ?? 0];
                        const placement = example?.data.current_placement;
                        if (!placement) {
                            return { error: { code: -1, message: "No example data" } };
                        }
                        return { result: placement };
                    });
                },
                render({ host }: GalleryContext) {
                    const _handleSlider = (e: InputEvent) => {
                        const slider = e.target as GlSlider;
                        timelineIndex = slider.value;
                        host.requestUpdate();
                    };

                    const example = timeline[timelineIndex ?? 0];

                    if (!example) {
                        return html`<div>No example found for group ${groupName} : ${timelineIndex}</div>`;
                    }

                    setupExample(store, example.data);

                    return html`<gl-stack style="width: 100%; height: 100%; overflow: hidden;">
                        <gl-slider min="0" max=${timeline.length - 1} step="1" @input=${_handleSlider}></gl-slider>
                        <output>${example.path}</output>
                        <df-flight></df-flight>
                    </gl-stack>`;
                },
            } satisfies GalleryEntry,
        ];
    }),
);

export default {
    ...timelineEntries,
    ...examplesToEntries(nonTimelineExamples, ({ data }) => ({
        setup() {
            setupExample(store, data);
        },
        render() {
            return html`<df-flight></df-flight>`;
        },
    })),
    "with pause points": {
        setup() {
            const data = {
                ...nonTimelineExamples[0]?.data,
                pause_points: [
                    {
                        board: "ring-light",
                        placement: "R1",
                        type: "fed",
                        part: null,
                    },
                    {
                        board: "ring-light",
                        placement: "U1",
                        type: "picked",
                        part: null,
                    },
                ],
            };
            setupExample(store, data as unknown as Flight);
        },
        render() {
            return html`<df-flight></df-flight>`;
        },
    },
};
