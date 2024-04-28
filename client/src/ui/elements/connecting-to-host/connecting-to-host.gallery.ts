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
        setup({ glimmer }) {
            glimmer.state = {
                connection: {
                    state: "connecting",
                },
            };
        },
        render() {
            return html`<gl-connecting-to-host></gl-connecting-to-host>`;
        },
    },
    error: {
        setup({ glimmer }) {
            glimmer.state = {
                connection: {
                    state: "closed",
                },
            };
        },
        render() {
            return html`<gl-connecting-to-host></gl-connecting-to-host>`;
        },
    },
} satisfies GalleryEntries;
