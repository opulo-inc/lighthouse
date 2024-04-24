/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "lit";
import type { GalleryEntries } from "../element-gallery/types";
import "./debug-show-object";

export default {
    default: {
        render() {
            return html`<gl-debug-show-object
                .object=${{
                    key: "value",
                    color: "blue",
                    options: { size: "large", volume: 123.45234, count: 3, "can-we-nest-more": { well: "yes!" } },
                    3: "keys can be numbers",
                }}></gl-debug-show-object>`;
        },
    },
} satisfies GalleryEntries;
