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
                <gl-field label="Example">
                    <gl-range name="range" value="25"></gl-range>
                </gl-field>
                <gl-field label="Fill-start">
                    <gl-range name="range" fill-start="50"></gl-range>
                </gl-field>
                <gl-field label="No fill">
                    <gl-range name="range" no-fill value="50"></gl-range>
                </gl-field>
                <gl-field label="Ticks">
                    <gl-range name="range" tick-step="10"></gl-range>
                </gl-field>
                <gl-field label="Disabled">
                    <gl-range name="range" disabled value="50"></gl-range>
                </gl-field>
            </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
