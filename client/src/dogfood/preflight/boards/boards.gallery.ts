/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./boards";
import type { Check } from "./schema";
import { store } from "./store";

import exampleCheckingBoards from "./example-data/00-checking_boards.json";
import exampleReady from "./example-data/03-ready.json";
import exampleDone from "./example-data/04-done.json";
import exampleOptional from "./example-data/optional.json";

const entries = mapValues(
    {
        optional: exampleOptional,
        checking: exampleCheckingBoards,
        ready: exampleReady,
        done: exampleDone,
    },
    (data) => ({
        setup() {
            store.set(store.getInitial());
            store.set(data as unknown as Check);
        },
        render() {
            return html`<pf-boards></pf-boards>`;
        },
    }),
) satisfies GalleryEntries;

export default entries;
