/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "./connecting-to-host";

export default {
    connecting: {
        render() {
            return html`<gl-connecting-to-host .status=${"connecting"}></gl-connecting-to-host>`;
        },
    },
    failed: {
        render() {
            return html`<gl-connecting-to-host
                .status=${"failed"}
                .error=${"Example connection error"}></gl-connecting-to-host>`;
        },
    },
} satisfies GalleryEntries;
