/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "../element-gallery";
import "./connecting-to-host";

export default {
    connecting: {
        render() {
            return html`<gl-connecting-to-host .state=${"connecting"}></gl-connecting-to-host>`;
        },
    },
    error: {
        render() {
            return html`<gl-connecting-to-host
                .state=${"closed"}
                .error=${"Example connection error"}></gl-connecting-to-host>`;
        },
    },
} satisfies GalleryEntries;
