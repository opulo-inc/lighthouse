/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./check-feeder";
import type { CheckFeeder } from "./schema";
import { store } from "./store";

import exampleAlreadyPresent from "./example-data/already_present.json";
import exampleAlreadyReady from "./example-data/already_ready.json";
import exampleCheckingPickPosition from "./example-data/checking_pick_position.json";
import exampleCheckingPresence from "./example-data/checking_presence.json";
import exampleDone from "./example-data/done.json";
import exampleInitial from "./example-data/initial.json";
import exampleMovingToPickPosition from "./example-data/moving_to_pick_position.json";
import exampleNotPresent from "./example-data/not_present.json";
import examplePresent from "./example-data/present.json";

const entries = mapValues(
    {
        initial: exampleInitial,
        "checking presence": { ...exampleCheckingPresence, busy: true },
        "not present": exampleNotPresent,
        present: examplePresent,
        "already present": exampleAlreadyPresent,
        "moving to pick position": { ...exampleMovingToPickPosition, busy: true },
        "checking pick position": exampleCheckingPickPosition,
        "already ready": exampleAlreadyReady,
        done: exampleDone,
    },
    (data) => ({
        setup() {
            store.set(store.getInitial());
            store.set(data as CheckFeeder);
        },
        render() {
            return html`<df-check-feeder></df-check-feeder>`;
        },
    }),
) satisfies GalleryEntries;

export default entries;
