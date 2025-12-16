/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./check-visual-home";
import type { CheckVisualHome } from "./schema";
import { store } from "./store";

import exampleDone from "./example-data/done.json";
import exampleErrored from "./example-data/errored.json";
import exampleInitial from "./example-data/initial.json";
import exampleMeasured from "./example-data/measured.json";
import exampleMeasuring from "./example-data/measuring.json";
import exampleMovedToStart from "./example-data/moved_to_start.json";
import exampleMovingToStart from "./example-data/moving_to_start.json";
import examplePrepared from "./example-data/prepared.json";
import exampleOptional from "./example-data/prepared_optional.json";

const entries = mapValues(
    {
        initial: exampleInitial,
        optional: exampleOptional,
        prepared: examplePrepared,
        "moving to start": { ...exampleMovingToStart, busy: true },
        "moved to start": exampleMovedToStart,
        measuring: { ...exampleMeasuring, busy: true },
        measured: exampleMeasured,
        errored: exampleErrored,
        done: exampleDone,
    },
    (data) => ({
        setup() {
            store.set(store.getInitial());
            store.set(data as unknown as CheckVisualHome);
        },
        render() {
            return html`<df-check-visual-home></df-check-visual-home>`;
        },
    }),
) satisfies GalleryEntries;

export default entries;
