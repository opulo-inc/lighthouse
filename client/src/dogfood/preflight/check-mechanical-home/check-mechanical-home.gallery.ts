/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./check-mechanical-home";
import type { CheckMechanicalHome } from "./schema";
import { store } from "./store";

import exampleAlreadyHomed from "./example-data/already_homed.json";
import exampleDone from "./example-data/done.json";
import exampleErrored from "./example-data/errored.json";
import exampleHomed from "./example-data/homed.json";
import exampleHoming from "./example-data/homing.json";
import exampleInitial from "./example-data/initial.json";
import examplePrepared from "./example-data/prepared.json";
import examplePreparing from "./example-data/preparing.json";

const entries = mapValues(
    {
        initial: exampleInitial,
        optional: exampleAlreadyHomed,
        preparing: { ...examplePreparing, busy: true },
        prepared: examplePrepared,
        homing: { ...exampleHoming, busy: true },
        errored: exampleErrored,
        homed: exampleHomed,
        done: exampleDone,
    },
    (data) => ({
        setup() {
            store.set(store.getInitial());
            store.set(data as CheckMechanicalHome);
        },
        render() {
            return html`<df-check-mechanical-home></df-check-mechanical-home>`;
        },
    }),
);

export default entries satisfies GalleryEntries;
