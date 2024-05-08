/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "../element-gallery";
import "./feeder-control";

export default {
    default: {
        render() {
            return html`<gl-feeder-control></gl-feeder-control>`;
        },
    },
} satisfies GalleryEntries;
