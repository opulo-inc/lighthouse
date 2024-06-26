/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { fillerTextLong } from "@glimmer/common/testing/filler";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "./console-output";

const fillerText = fillerTextLong.split(". ").join("\n").repeat(10);

export default {
    example: {
        render() {
            return html`<gl-console-output>Hello, world!</gl-console-output>`;
        },
    },
    scroll: {
        render() {
            return html`<gl-console-output>${fillerText}</gl-console-output>`;
        },
    },
} satisfies GalleryEntries;
