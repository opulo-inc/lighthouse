/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./check-feeders";
import { store, type CheckFeedersActivity } from "./store";

import checkingData from "./example-data/checking.json";
import preparingData from "./example-data/preparing.json";
import readyOptionalData from "./example-data/ready-optional.json";
import readyData from "./example-data/ready.json";

type ExampleData = Partial<CheckFeedersActivity>;

function makeEntry(example: Partial<CheckFeedersActivity>) {
    return {
        setup() {
            store.set({ ...store.getInitial(), ...example });
        },
        render() {
            return html`<df-check-feeders></df-check-feeders>`;
        },
    };
}

export default {
    preparing: makeEntry(preparingData as ExampleData),
    checking: makeEntry(checkingData as ExampleData),
    ready: makeEntry(readyData as ExampleData),
    optional: makeEntry(readyOptionalData as ExampleData),
} satisfies GalleryEntries;
