/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./board";
import type { BoardCheck } from "./schema";
import { boardStore } from "./store";

import exampleCheckingFiducials from "./example-data/01-checking_boards-0-checking_fiducials.json";
import exampleReady from "./example-data/02-checking_boards-0-ready.json";
import exampleOptional from "./example-data/checking_boards-0-optional.json";

const entries = mapValues(
    {
        optional: exampleOptional,
        checking: exampleCheckingFiducials,
        ready: exampleReady,
    },
    (data) => ({
        setup() {
            boardStore.set(boardStore.getInitial());
            boardStore.set(data as unknown as BoardCheck);
        },
        render() {
            return html`<pf-board></pf-board>`;
        },
    }),
) satisfies GalleryEntries;

export default entries;
