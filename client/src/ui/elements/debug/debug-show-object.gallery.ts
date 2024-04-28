/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "../element-gallery";
import "./debug-show-object";

export default {
    default: {
        render() {
            return html`<gl-debug-show-object
                .object=${{
                    key: "value",
                    color: "blue",
                    options: { size: "large", volume: 123.45234, count: 3, can_we_nest_more: { well: "yes!" } },
                    3: "keys can be numbers",
                    array: [1, 2, 3, "a", "b"],
                }}></gl-debug-show-object>`;
        },
    },
} satisfies GalleryEntries;
