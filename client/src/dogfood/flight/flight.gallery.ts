/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import type { GlSlider } from "@glimmer/elements";
import type { GalleryContext, GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./flight";

import autonomousExamples from "glob:./example-data/autonomous-*.json";
import type { Flight } from "./schema";
import { store } from "./store";

const autonomousExampleKeys = Array.from(Object.keys(autonomousExamples));

let currentKey = autonomousExampleKeys[0];

const entries = mapValues(
    {
        example: autonomousExamples,
    },
    (data) => ({
        setup() {},
        render({ host }: GalleryContext) {
            const _handleSlider = (e: InputEvent) => {
                const slider = e.target as GlSlider;
                const index = slider.value;
                currentKey = autonomousExampleKeys[index];
                host.requestUpdate();
            };

            const data = autonomousExamples[currentKey ?? ""];

            store.set(store.getInitial());
            store.set(data as unknown as Flight);

            return html` <gl-stack>
                <gl-slider min="0" max=${autonomousExampleKeys.length - 1} step="1" @input=${_handleSlider}></gl-slider>
                <df-flight></df-flight>
            </gl-stack>`;
        },
    }),
);

export default entries satisfies GalleryEntries;
