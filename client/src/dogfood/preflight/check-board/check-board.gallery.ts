/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./check-board";
import type { CheckBoard } from "./schema";
import { store } from "./store";

import exampleOptional from "./example-data/already_ready.json";
import exampleCheckingBoards from "./example-data/checking_fiducials.json";
import exampleDone from "./example-data/done.json";
import exampleInitial from "./example-data/initial.json";
import exampleReady from "./example-data/ready.json";

const entries = mapValues(
    {
        initial: exampleInitial,
        checking: exampleCheckingBoards,
        ready: exampleReady,
        optional: exampleOptional,
        done: exampleDone,
    },
    (data) => ({
        setup() {
            store.set(store.getInitial());
            store.set(data as CheckBoard);
        },
        render() {
            return html`<df-check-board></df-check-board>`;
        },
    }),
) satisfies GalleryEntries;

export default entries;
