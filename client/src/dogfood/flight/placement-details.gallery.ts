/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import takeoverAlignErrExample from "./example-data/takeover_align_err.json";
import takeoverAlignOkAdjustedExample from "./example-data/takeover_align_ok+adjusted.json";
import takeoverAlignOkExample from "./example-data/takeover_align_ok.json";
import takeoverFeedErrExample from "./example-data/takeover_feed_err.json";
import takeoverFeedOkExample from "./example-data/takeover_feed_ok.json";
import takeoverPickErrExample from "./example-data/takeover_pick_err.json";
import takeoverPickOkExample from "./example-data/takeover_pick_ok.json";

import { mapValues } from "@glimmer/common/object";
import "./placement-details";

const generated = mapValues(
    {
        "feed err": takeoverFeedErrExample,
        "feed ok": takeoverFeedOkExample,
        "pick err": takeoverPickErrExample,
        "pick ok": takeoverPickOkExample,
        "align ok": takeoverAlignOkExample,
        "align ok adjusted": takeoverAlignOkAdjustedExample,
        "align err": takeoverAlignErrExample,
    },
    (data, key) => ({
        render() {
            const placement = data.current_placement;
            return html`<df-placement-details .placement=${placement}></df-placement-details>`;
        },
    }),
);

export default {
    ...generated,
} satisfies GalleryEntries;
