/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import "@glimmer/elements/layout";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "./range";

export default {
    default: {
        render() {
            return html`<gl-stack>
                <gl-range label="Example" value="25"></gl-range>
                <gl-range label="Fill-start" fill-start="50"></gl-range>
                <gl-range label="No fill" no-fill value="50"></gl-range>
                <gl-range label="Ticks" tick-step="10"></gl-range>
                <gl-range disabled label="Disabled" value="50"></gl-range>
            </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
