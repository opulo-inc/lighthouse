/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./feeders";
import type { Check, FeederCheck } from "./schema";
import { feederStore, store } from "./store";

import example00CheckingPresence from "./example-data/00-checking_presence.json";
import example01CheckingFeeders from "./example-data/01-checking_feeders.json";
import example02Feeder0Initial from "./example-data/02-checking_feeders-0-initial.json";
import example03Feeder0Present from "./example-data/03-checking_feeders-0-present.json";
import example04Feeder0CheckingPickPosition from "./example-data/04-checking_feeders-0-checking_pick_position.json";
import example14Ready from "./example-data/14-ready.json";
import example15Done from "./example-data/15-done.json";
import exampleOptional from "./example-data/optional.json";

const entries = mapValues(
    {
        "1. checking presence": [{ ...example00CheckingPresence, busy: true }, {}],
        "2. feeder 0 initial": [example01CheckingFeeders, example02Feeder0Initial],
        "3. feeder 0 present": [example01CheckingFeeders, example03Feeder0Present],
        "4. feeder 0 moving": [
            example01CheckingFeeders,
            { ...example04Feeder0CheckingPickPosition, state: "moving_to_pick_position" },
        ],
        "5. feeder 0 checking": [example01CheckingFeeders, example04Feeder0CheckingPickPosition],
        "6. ready": [example14Ready, {}],
        "7. done": [example15Done, {}],
        optional: [exampleOptional, {}],
    },
    ([data, feederData]) => ({
        setup() {
            store.set(store.getInitial());
            store.set(data as Check);
            feederStore.set(feederStore.getInitial());
            feederStore.set(feederData as FeederCheck);
        },
        render() {
            return html`<pf-feeders></pf-feeders>`;
        },
    }),
) satisfies GalleryEntries;

export default entries;
